from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db.repository import HistoryRepository
from app.parsers.realtime_output import RealtimeOutputParser
from app.parsers.result_normalizer import ResultNormalizer
from app.routes.web import router
from app.services.command_builder import CommandBuilder
from app.services.executable_resolver import ExecutableResolver
from app.services.iperf_runner import IperfRunner
from app.services.test_manager import TestManager
from app.services.websocket_manager import WebSocketManager


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    repository = HistoryRepository(settings.sqlite_path)
    websocket_manager = WebSocketManager()
    runner = IperfRunner(
        resolver=ExecutableResolver(settings.iperf3_path),
        command_builder=CommandBuilder(),
        parser=RealtimeOutputParser(),
        normalizer=ResultNormalizer(),
        results_dir=settings.results_dir,
    )
    test_manager = TestManager(runner, repository, websocket_manager)
    app.state.settings = settings
    app.state.services = {
        "repository": repository,
        "websocket_manager": websocket_manager,
        "test_manager": test_manager,
    }
    yield


app = FastAPI(title="LiveU iPerf3 Tester", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(router)
