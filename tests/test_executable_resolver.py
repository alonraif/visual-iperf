import os
from pathlib import Path

import pytest

from app.services.executable_resolver import ExecutableResolutionError, ExecutableResolver


def test_resolves_explicit_executable(tmp_path: Path):
    fake = tmp_path / "iperf3"
    fake.write_text("#!/bin/sh\n", encoding="utf-8")
    fake.chmod(0o755)

    resolver = ExecutableResolver(str(fake))

    assert resolver.resolve() == str(fake)


def test_raises_when_explicit_executable_missing():
    resolver = ExecutableResolver("/does/not/exist/iperf3")

    with pytest.raises(ExecutableResolutionError):
        resolver.resolve()


def test_resolves_from_path(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("PATH", os.environ.get("PATH", ""))
    monkeypatch.setattr("shutil.which", lambda name: "/usr/bin/iperf3" if name == "iperf3" else None)

    resolver = ExecutableResolver(None)

    assert resolver.resolve() == "/usr/bin/iperf3"
