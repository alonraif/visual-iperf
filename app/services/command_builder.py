from __future__ import annotations

import shlex

from app.models.schemas import TestRequest


class CommandBuilder:
    def build(self, executable: str, request: TestRequest) -> list[str]:
        command: list[str] = [executable, "--forceflush", "-c", request.server, "-p", str(request.port)]
        if request.protocol == "udp":
            command.append("-u")
        if request.duration:
            command.extend(["-t", str(request.duration)])
        if request.bitrate:
            command.extend(["-b", request.bitrate])
        if request.parallel_streams:
            command.extend(["-P", str(request.parallel_streams)])
        if request.reverse:
            command.append("-R")
        if request.bidirectional:
            command.append("--bidir")
        if request.get_server_output:
            command.append("--get-server-output")
        if request.omit_seconds:
            command.extend(["-O", str(request.omit_seconds)])
        if request.report_interval:
            command.extend(["-i", str(request.report_interval)])
        if request.bind_address:
            command.extend(["-B", request.bind_address])
        if request.tcp_window:
            command.extend(["-w", request.tcp_window])
        if request.mss:
            command.extend(["-M", str(request.mss)])
        if request.ip_version == "4":
            command.append("-4")
        if request.ip_version == "6":
            command.append("-6")
        if request.extra_arguments:
            command.extend(self._sanitize_extra_args(request.extra_arguments))
        return command

    def _sanitize_extra_args(self, extra_arguments: str) -> list[str]:
        tokens = shlex.split(extra_arguments)
        blocked = {"--json", "-J", "--get-server-output"}
        cleaned: list[str] = []
        for token in tokens:
            if token in blocked:
                continue
            cleaned.append(token)
        return cleaned
