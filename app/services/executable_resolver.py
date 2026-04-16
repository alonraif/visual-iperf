from __future__ import annotations

import os
import shutil
from pathlib import Path


class ExecutableResolutionError(RuntimeError):
    """Raised when iperf3 cannot be resolved."""


class ExecutableResolver:
    def __init__(self, env_path: str | None = None) -> None:
        self.env_path = env_path

    def resolve(self) -> str:
        if self.env_path:
            candidate = Path(self.env_path).expanduser()
            if candidate.exists() and os.access(candidate, os.X_OK):
                return str(candidate)
            raise ExecutableResolutionError(
                f"IPERF3_PATH is set to '{self.env_path}' but the executable was not found or is not executable."
            )

        found = shutil.which("iperf3")
        if found:
            return found

        common_names = ["iperf3.exe", "iperf3"]
        for name in common_names:
            fallback = shutil.which(name)
            if fallback:
                return fallback

        raise ExecutableResolutionError(
            "iperf3 executable not found. Set IPERF3_PATH or run the app in Docker where iperf3 is installed "
            "as a system package in the container image."
        )
