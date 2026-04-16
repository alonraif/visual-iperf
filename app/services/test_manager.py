from __future__ import annotations

import asyncio
from typing import Any

from app.db.repository import HistoryRepository
from app.models.schemas import RunningState, TestRequest, TestResult
from app.services.iperf_runner import IperfRunner
from app.services.websocket_manager import WebSocketManager


class TestManager:
    def __init__(self, runner: IperfRunner, repository: HistoryRepository, websocket_manager: WebSocketManager) -> None:
        self.runner = runner
        self.repository = repository
        self.websocket_manager = websocket_manager
        self._lock = asyncio.Lock()
        self._current_task: asyncio.Task[TestResult] | None = None
        self._running_state = RunningState()
        self._latest_result: TestResult | None = None

    @property
    def running_state(self) -> RunningState:
        return self._running_state

    @property
    def latest_result(self) -> TestResult | None:
        return self._latest_result

    async def start_test(self, request: TestRequest) -> dict[str, Any]:
        async with self._lock:
            if self._current_task and not self._current_task.done():
                raise RuntimeError("A test is already running.")
            self._running_state = RunningState(state="running", protocol=request.protocol, server=request.server)
            self._current_task = asyncio.create_task(self._run_and_store(request))
            return {"message": "Test started"}

    async def _run_and_store(self, request: TestRequest) -> TestResult:
        async def on_update(message: dict[str, Any]) -> None:
            payload = message.get("payload")
            if message["type"] in {"state", "interval"}:
                self._running_state = RunningState.model_validate(payload)
            elif message["type"] == "completed":
                result = TestResult.model_validate(payload)
                self._latest_result = result
                self._running_state = RunningState(
                    test_id=result.test_id,
                    state=result.state,
                    started_at=result.started_at,
                    elapsed_seconds=result.summary.duration_seconds if result.summary and result.summary.duration_seconds else 0,
                    protocol=result.request.protocol,
                    server=result.request.server,
                    message=f"Test {result.state}",
                )
            await self.websocket_manager.broadcast(message)

        result = await self.runner.run(request, on_update)
        self.repository.save_result(result)
        self._latest_result = result
        return result

    async def stop_test(self) -> dict[str, Any]:
        stopped = await self.runner.stop()
        return {"message": "Stop signal sent" if stopped else "No running test"}
