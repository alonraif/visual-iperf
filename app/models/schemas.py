from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


StateLiteral = Literal["idle", "running", "completed", "failed", "cancelled"]


class TestRequest(BaseModel):
    server: str
    port: int = 5201
    protocol: Literal["tcp", "udp"] = "tcp"
    duration: int = Field(default=10, ge=1)
    bitrate: str | None = None
    parallel_streams: int = Field(default=1, ge=1)
    reverse: bool = False
    bidirectional: bool = False
    get_server_output: bool = True
    omit_seconds: int = Field(default=0, ge=0)
    report_interval: int = Field(default=1, ge=1)
    bind_address: str | None = None
    tcp_window: str | None = None
    mss: int | None = Field(default=None, gt=0)
    ip_version: Literal["any", "4", "6"] = "any"
    extra_arguments: str | None = None
    label: str | None = None
    case_number: str | None = None
    notes: str | None = None

    @field_validator("server")
    @classmethod
    def server_must_not_be_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Server IP / hostname is required.")
        return value.strip()

    @model_validator(mode="after")
    def validate_conflicts(self) -> "TestRequest":
        if self.reverse and self.bidirectional:
            raise ValueError("Reverse and bidirectional modes cannot be enabled together.")
        return self


class RemoteParseRequest(TestRequest):
    raw_client_output: str | None = None
    raw_server_output: str | None = None

    @model_validator(mode="after")
    def validate_remote_output(self) -> "RemoteParseRequest":
        if not (self.raw_client_output and self.raw_client_output.strip()) and not (self.raw_server_output and self.raw_server_output.strip()):
            raise ValueError("At least one of client output or server output must be provided for remote parsing.")
        return self


class IntervalStat(BaseModel):
    stream_id: str = "sum"
    start: float
    end: float
    seconds: float
    bytes_transferred: int | None = None
    bits_per_second: float | None = None
    throughput_mbps: float | None = None
    jitter_ms: float | None = None
    lost_packets: int | None = None
    total_packets: int | None = None
    loss_percent: float | None = None
    retransmits: int | None = None
    raw_line: str


class FinalSummary(BaseModel):
    average_throughput_mbps: float | None = None
    total_transfer_bytes: int | None = None
    protocol: str
    duration_seconds: float | None = None
    jitter_ms: float | None = None
    packet_loss_percent: float | None = None
    retransmits: int | None = None
    sender_mbps: float | None = None
    receiver_mbps: float | None = None


class TestResult(BaseModel):
    test_id: str
    started_at: datetime
    completed_at: datetime | None = None
    state: StateLiteral
    request: TestRequest
    command: list[str]
    executable_path: str
    stdout_text: str = ""
    stderr_text: str = ""
    exit_code: int | None = None
    intervals: list[IntervalStat] = Field(default_factory=list)
    server_intervals: list[IntervalStat] = Field(default_factory=list)
    summary: FinalSummary | None = None
    server_summary: FinalSummary | None = None
    server_output_text: str = ""
    raw_json: dict[str, Any] | None = None
    saved_json_path: Path | None = None
    saved_csv_path: Path | None = None


class HistoryRecord(BaseModel):
    id: int
    test_id: str
    started_at: datetime
    server: str
    protocol: str
    port: int
    duration: int
    label: str | None = None
    case_number: str | None = None
    state: StateLiteral
    average_throughput_mbps: float | None = None
    packet_loss_percent: float | None = None
    jitter_ms: float | None = None
    retransmits: int | None = None
    result_json_path: str | None = None
    result_csv_path: str | None = None


class RunningState(BaseModel):
    test_id: str | None = None
    state: StateLiteral = "idle"
    started_at: datetime | None = None
    elapsed_seconds: float = 0
    current_bitrate_mbps: float | None = None
    latest_interval: IntervalStat | None = None
    protocol: str | None = None
    server: str | None = None
    jitter_ms: float | None = None
    loss_percent: float | None = None
    retransmits: int | None = None
    progress_percent: float | None = None
    message: str | None = None
