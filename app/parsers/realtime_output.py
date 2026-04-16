from __future__ import annotations

import re
from typing import Any

from app.models.schemas import FinalSummary, IntervalStat, TestRequest

INTERVAL_PATTERN = re.compile(
    r"""
    ^\[
    \s*(?P<stream>(?:SUM|\d+))
    \]
    (?:\[
    (?P<direction>[A-Z-]+)
    \])?\s+
    (?P<start>\d+(?:\.\d+)?)-\s*(?P<end>\d+(?:\.\d+)?)\s+sec\s+
    (?P<transfer>[\d.]+)\s+(?P<transfer_unit>[KMG]?Bytes)\s+
    (?P<bitrate>[\d.]+)\s+(?P<bitrate_unit>[KMG]?bits/sec)
    (?:\s+(?P<jitter>[\d.]+)\s+ms)?
    (?:\s+(?P<lost>\d+)\/(?P<total>\d+)\s+\((?P<loss_pct>[\d.]+)%\))?
    (?:\s+(?P<retransmits>\d+))?
    (?:\s+(?P<role>sender|receiver))?
    """,
    re.VERBOSE,
)

SUMMARY_PATTERN = re.compile(r"(sender|receiver)$", re.IGNORECASE)


def _to_bytes(value: float, unit: str) -> int:
    scale = {"Bytes": 1, "KBytes": 1024, "MBytes": 1024**2, "GBytes": 1024**3}
    return int(value * scale[unit])


def _to_bits_per_second(value: float, unit: str) -> float:
    scale = {"bits/sec": 1, "Kbits/sec": 1_000, "Mbits/sec": 1_000_000, "Gbits/sec": 1_000_000_000}
    return value * scale[unit]


class RealtimeOutputParser:
    def parse_interval(self, line: str) -> IntervalStat | None:
        cleaned = line.strip()
        if not cleaned.startswith("["):
            return None
        match = INTERVAL_PATTERN.search(cleaned)
        if not match:
            return None
        data = match.groupdict()
        if data.get("role"):
            return None
        bits_per_second = _to_bits_per_second(float(data["bitrate"]), data["bitrate_unit"])
        lost_packets = int(data["lost"]) if data.get("lost") else None
        total_packets = int(data["total"]) if data.get("total") else None
        stream_id = data["stream"].lower()
        if data.get("direction"):
            stream_id = f"{stream_id}-{data['direction'].lower()}"
        return IntervalStat(
            stream_id=stream_id,
            start=float(data["start"]),
            end=float(data["end"]),
            seconds=float(data["end"]) - float(data["start"]),
            bytes_transferred=_to_bytes(float(data["transfer"]), data["transfer_unit"]),
            bits_per_second=bits_per_second,
            throughput_mbps=bits_per_second / 1_000_000,
            jitter_ms=float(data["jitter"]) if data.get("jitter") else None,
            lost_packets=lost_packets,
            total_packets=total_packets,
            loss_percent=float(data["loss_pct"]) if data.get("loss_pct") else None,
            retransmits=int(data["retransmits"]) if data.get("retransmits") else None,
            raw_line=line.rstrip(),
        )

    def parse_summary_line(self, line: str) -> dict[str, Any] | None:
        cleaned = line.strip()
        if not cleaned.startswith("["):
            return None
        match = INTERVAL_PATTERN.search(cleaned)
        if not match:
            return None
        data = match.groupdict()
        role = data.get("role")
        if not role:
            return None
        bits_per_second = _to_bits_per_second(float(data["bitrate"]), data["bitrate_unit"])
        lost_packets = int(data["lost"]) if data.get("lost") else None
        total_packets = int(data["total"]) if data.get("total") else None
        stream_id = data["stream"].lower()
        if data.get("direction"):
            stream_id = f"{stream_id}-{data['direction'].lower()}"
        interval = IntervalStat(
            stream_id=stream_id,
            start=float(data["start"]),
            end=float(data["end"]),
            seconds=float(data["end"]) - float(data["start"]),
            bytes_transferred=_to_bytes(float(data["transfer"]), data["transfer_unit"]),
            bits_per_second=bits_per_second,
            throughput_mbps=bits_per_second / 1_000_000,
            jitter_ms=float(data["jitter"]) if data.get("jitter") else None,
            lost_packets=lost_packets,
            total_packets=total_packets,
            loss_percent=float(data["loss_pct"]) if data.get("loss_pct") else None,
            retransmits=int(data["retransmits"]) if data.get("retransmits") else None,
            raw_line=line.rstrip(),
        )
        return {"role": role, "interval": interval}

    def extract_server_output(self, stdout_lines: list[str]) -> str:
        markers = ("server output:", "server output", "received json data from server")
        start_index: int | None = None
        for index, line in enumerate(stdout_lines):
            if any(marker in line.lower() for marker in markers):
                start_index = index
                break
        if start_index is None:
            return ""
        return "\n".join(line for line in stdout_lines[start_index:] if line.strip())

    def parse_intervals_from_text(self, text: str) -> list[IntervalStat]:
        intervals: list[IntervalStat] = []
        for line in text.splitlines():
            parsed = self.parse_interval(line.strip())
            if parsed:
                intervals.append(parsed)
        return intervals

    def parse_server_summary(self, request: TestRequest, server_output_text: str) -> FinalSummary | None:
        if not server_output_text.strip():
            return None

        parsed_intervals: list[dict[str, Any]] = []
        for line in server_output_text.splitlines():
            parsed = self.parse_summary_line(line.strip())
            if parsed:
                parsed_intervals.append(parsed)

        return self.build_summary_from_entries(request, parsed_intervals)

    def build_summary_from_entries(
        self,
        request: TestRequest,
        parsed_intervals: list[dict[str, Any]],
    ) -> FinalSummary | None:
        if not parsed_intervals:
            return None

        receiver_entry = next((item for item in reversed(parsed_intervals) if item["role"] == "receiver"), None)
        sender_entry = next((item for item in reversed(parsed_intervals) if item["role"] == "sender"), None)
        preferred_entry = receiver_entry or sender_entry or parsed_intervals[-1]
        interval: IntervalStat = preferred_entry["interval"]
        sender_interval: IntervalStat | None = sender_entry["interval"] if sender_entry else None
        receiver_interval: IntervalStat | None = receiver_entry["interval"] if receiver_entry else interval

        return FinalSummary(
            average_throughput_mbps=interval.throughput_mbps,
            total_transfer_bytes=interval.bytes_transferred,
            protocol=request.protocol,
            duration_seconds=interval.end,
            jitter_ms=interval.jitter_ms,
            packet_loss_percent=interval.loss_percent,
            retransmits=interval.retransmits,
            sender_mbps=sender_interval.throughput_mbps if sender_interval else None,
            receiver_mbps=receiver_interval.throughput_mbps if receiver_interval else None,
        )
