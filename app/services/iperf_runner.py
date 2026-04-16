from __future__ import annotations

import asyncio
import csv
import json
import logging
import uuid
from contextlib import suppress
from datetime import datetime
from pathlib import Path
from typing import Awaitable, Callable

from app.models.schemas import RunningState, TestRequest, TestResult
from app.parsers.realtime_output import RealtimeOutputParser
from app.parsers.result_normalizer import ResultNormalizer
from app.services.command_builder import CommandBuilder
from app.services.executable_resolver import ExecutableResolver

logger = logging.getLogger(__name__)

UpdateCallback = Callable[[dict], Awaitable[None]]


class IperfRunner:
    def __init__(
        self,
        resolver: ExecutableResolver,
        command_builder: CommandBuilder,
        parser: RealtimeOutputParser,
        normalizer: ResultNormalizer,
        results_dir: Path,
    ) -> None:
        self.resolver = resolver
        self.command_builder = command_builder
        self.parser = parser
        self.normalizer = normalizer
        self.results_dir = results_dir
        self._process: asyncio.subprocess.Process | None = None
        self._stop_requested = False

    async def stop(self) -> bool:
        if not self._process or self._process.returncode is not None:
            return False
        self._stop_requested = True
        self._process.terminate()
        with suppress(ProcessLookupError):
            await asyncio.wait_for(self._process.wait(), timeout=5)
        if self._process.returncode is None:
            self._process.kill()
        return True

    async def run(self, request: TestRequest, on_update: UpdateCallback) -> TestResult:
        self._stop_requested = False
        executable = self.resolver.resolve()
        command = self.command_builder.build(executable, request)
        test_id = uuid.uuid4().hex
        started_at = datetime.utcnow()
        stdout_lines: list[str] = []
        server_output_lines: list[str] = []
        stderr_lines: list[str] = []
        client_summary_entries: list[dict] = []
        intervals = []
        in_server_output_block = False
        state = RunningState(
            test_id=test_id,
            state="running",
            started_at=started_at,
            protocol=request.protocol,
            server=request.server,
            message="Starting iperf3 client test",
        )
        await on_update({"type": "state", "payload": state.model_dump(mode="json")})

        logger.info("Running iperf3 command: %s", command)
        self._process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        assert self._process.stdout is not None
        assert self._process.stderr is not None

        async def read_stdout() -> None:
            nonlocal in_server_output_block
            while True:
                line = await self._process.stdout.readline()
                if not line:
                    break
                text = line.decode(errors="replace").rstrip()
                stdout_lines.append(text)
                lowered = text.lower()
                if (
                    "server output:" in lowered
                    or lowered.startswith("server output")
                    or "received json data from server" in lowered
                ):
                    in_server_output_block = True
                if in_server_output_block:
                    server_output_lines.append(text)
                    await on_update({"type": "stdout", "payload": text})
                    continue
                interval = self.parser.parse_interval(text)
                if interval:
                    if (
                        request.protocol == "udp"
                        and interval.retransmits is not None
                        and interval.jitter_ms is None
                        and interval.loss_percent is None
                        and interval.total_packets is None
                    ):
                        interval.total_packets = interval.retransmits
                        interval.retransmits = None
                    intervals.append(interval)
                    elapsed = max(interval.end, 0.0)
                    progress = min(100.0, (elapsed / request.duration) * 100) if request.duration else None
                    current_state = RunningState(
                        test_id=test_id,
                        state="running",
                        started_at=started_at,
                        elapsed_seconds=elapsed,
                        current_bitrate_mbps=interval.throughput_mbps,
                        latest_interval=interval,
                        protocol=request.protocol,
                        server=request.server,
                        jitter_ms=interval.jitter_ms,
                        loss_percent=interval.loss_percent,
                        retransmits=interval.retransmits,
                        progress_percent=progress,
                        message="Receiving live interval updates",
                    )
                    await on_update({"type": "interval", "payload": current_state.model_dump(mode="json")})
                else:
                    parsed_summary = self.parser.parse_summary_line(text)
                    if parsed_summary:
                        client_summary_entries.append(parsed_summary)
                    await on_update({"type": "stdout", "payload": text})

        async def read_stderr() -> None:
            while True:
                line = await self._process.stderr.readline()
                if not line:
                    break
                text = line.decode(errors="replace").rstrip()
                stderr_lines.append(text)
                await on_update({"type": "stderr", "payload": text})

        await asyncio.gather(read_stdout(), read_stderr())
        exit_code = await self._process.wait()
        completed_at = datetime.utcnow()
        final_state = "completed" if exit_code == 0 else "failed"
        if self._stop_requested or (exit_code != 0 and any("terminated" in line.lower() for line in stderr_lines)):
            final_state = "cancelled"

        summary = self.normalizer.normalize(request, intervals)
        client_summary = self.parser.build_summary_from_entries(request, client_summary_entries)
        if client_summary:
            summary = client_summary
        server_output_text = self.parser.extract_server_output(server_output_lines or stdout_lines)
        server_intervals = self.parser.parse_intervals_from_text(server_output_text)
        server_summary = self.parser.parse_server_summary(request, server_output_text)
        result = TestResult(
            test_id=test_id,
            started_at=started_at,
            completed_at=completed_at,
            state=final_state,
            request=request,
            command=command,
            executable_path=executable,
            stdout_text="\n".join(stdout_lines),
            stderr_text="\n".join(stderr_lines),
            exit_code=exit_code,
            intervals=intervals,
            server_intervals=server_intervals,
            summary=summary,
            server_summary=server_summary,
            server_output_text=server_output_text,
            raw_json=None,
        )
        result.saved_json_path, result.saved_csv_path = self._persist_result_files(result)
        await on_update({"type": "completed", "payload": result.model_dump(mode="json")})
        self._process = None
        self._stop_requested = False
        return result

    def _persist_result_files(self, result: TestResult) -> tuple[Path, Path]:
        json_path = self.results_dir / f"{result.test_id}.json"
        csv_path = self.results_dir / f"{result.test_id}.csv"
        json_path.write_text(json.dumps(result.model_dump(mode="json"), indent=2), encoding="utf-8")
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "stream_id",
                    "start",
                    "end",
                    "seconds",
                    "bytes_transferred",
                    "bits_per_second",
                    "throughput_mbps",
                    "jitter_ms",
                    "lost_packets",
                    "total_packets",
                    "loss_percent",
                    "retransmits",
                ]
            )
            for interval in result.intervals:
                writer.writerow(
                    [
                        interval.stream_id,
                        interval.start,
                        interval.end,
                        interval.seconds,
                        interval.bytes_transferred,
                        interval.bits_per_second,
                        interval.throughput_mbps,
                        interval.jitter_ms,
                        interval.lost_packets,
                        interval.total_packets,
                        interval.loss_percent,
                        interval.retransmits,
                    ]
                )
        return json_path, csv_path
