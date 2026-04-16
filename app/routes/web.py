from __future__ import annotations

import json
import shlex
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from app.models.schemas import RemoteParseRequest, TestRequest

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))


def get_services(request: Request):
    return request.app.state.services


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "title": "LiveU iPerf3 Tester"},
    )


@router.get("/health")
async def health(request: Request):
    services = request.app.state.services
    return {"status": "ok", "state": services["test_manager"].running_state.state}


@router.get("/api/config")
async def get_config(request: Request):
    settings = request.app.state.settings
    return {
        "app_host": settings.app_host,
        "app_port": settings.app_port,
        "data_dir": str(settings.data_dir),
        "sqlite_path": str(settings.sqlite_path),
        "running_state": request.app.state.services["test_manager"].running_state.model_dump(mode="json"),
    }


@router.post("/api/tests/start")
async def start_test(payload: TestRequest, request: Request):
    manager = request.app.state.services["test_manager"]
    try:
        return await manager.start_test(payload)
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/tests/stop")
async def stop_test(request: Request):
    manager = request.app.state.services["test_manager"]
    return await manager.stop_test()


@router.get("/api/tests/current")
async def current_state(request: Request):
    manager = request.app.state.services["test_manager"]
    result = manager.latest_result.model_dump(mode="json") if manager.latest_result else None
    return {"running_state": manager.running_state.model_dump(mode="json"), "latest_result": result}


@router.post("/api/remote/parse")
async def parse_remote_output(payload: RemoteParseRequest, request: Request):
    manager = request.app.state.services["test_manager"]
    parser = manager.runner.parser
    normalizer = manager.runner.normalizer

    client_text = (payload.raw_client_output or "").strip()
    server_text = (payload.raw_server_output or "").strip()

    intervals = parser.parse_intervals_from_text(client_text)
    if not intervals and server_text:
        intervals = parser.parse_intervals_from_text(server_text)

    summary = normalizer.normalize(payload, intervals) if intervals else None
    if not summary and server_text:
        summary_entries = []
        for line in server_text.splitlines():
            parsed = parser.parse_summary_line(line.strip())
            if parsed:
                summary_entries.append(parsed)
        if summary_entries:
            summary = parser.build_summary_from_entries(payload, summary_entries)

    server_output_text = server_text or parser.extract_server_output(client_text.splitlines())
    server_summary = parser.parse_server_summary(payload, server_output_text) if server_output_text else None

    return {
        "request": payload.model_dump(mode="json"),
        "command": [
            "iperf3",
            "-c",
            payload.server,
            "-p",
            str(payload.port),
            *(["-u"] if payload.protocol == "udp" else []),
            *(["-t", str(payload.duration)] if payload.duration else []),
            *(["-b", payload.bitrate] if payload.bitrate else []),
            *(["-P", str(payload.parallel_streams)] if payload.parallel_streams else []),
            *(["-R"] if payload.reverse else []),
            *(["--bidir"] if payload.bidirectional else []),
            *(["--get-server-output"] if payload.get_server_output else []),
            *(["-O", str(payload.omit_seconds)] if payload.omit_seconds else []),
            *(["-i", str(payload.report_interval)] if payload.report_interval else []),
            *(["-B", payload.bind_address] if payload.bind_address else []),
            *(["-w", payload.tcp_window] if payload.tcp_window else []),
            *(["-M", str(payload.mss)] if payload.mss else []),
            *(["-4"] if payload.ip_version == "4" else []),
            *(["-6"] if payload.ip_version == "6" else []),
            *(shlex.split(payload.extra_arguments) if payload.extra_arguments else []),
        ],
        "stdout_text": client_text,
        "stderr_text": "",
        "intervals": [item.model_dump(mode="json") for item in intervals],
        "summary": summary.model_dump(mode="json") if summary else None,
        "server_summary": server_summary.model_dump(mode="json") if server_summary else None,
        "server_output_text": server_output_text,
        "state": "completed",
    }


@router.get("/api/history")
async def history(request: Request, q: str | None = Query(default=None)):
    repository = request.app.state.services["repository"]
    return [item.model_dump(mode="json") for item in repository.list_results(q)]


@router.delete("/api/history")
async def clear_history(request: Request):
    repository = request.app.state.services["repository"]
    repository.delete_all()
    return {"message": "History cleared"}


@router.get("/api/results/{test_id}")
async def result_detail(test_id: str, request: Request):
    repository = request.app.state.services["repository"]
    payload = repository.get_result_payload(test_id)
    if not payload:
        raise HTTPException(status_code=404, detail="Result not found")
    return JSONResponse(payload)


@router.get("/api/results/{test_id}/export/{export_type}")
async def export_result(test_id: str, export_type: str, request: Request):
    repository = request.app.state.services["repository"]
    payload = repository.get_result_payload(test_id)
    if not payload:
        raise HTTPException(status_code=404, detail="Result not found")
    path_key = "saved_json_path" if export_type == "json" else "saved_csv_path"
    file_path = payload.get(path_key)
    if not file_path:
        raise HTTPException(status_code=404, detail="Export file not found")
    return FileResponse(file_path, filename=Path(file_path).name)


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    app = websocket.app
    manager = app.state.services["websocket_manager"]
    test_manager = app.state.services["test_manager"]
    await manager.connect(websocket)
    try:
        await websocket.send_text(
            json.dumps({"type": "state", "payload": test_manager.running_state.model_dump(mode="json")})
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
