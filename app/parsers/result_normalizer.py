from __future__ import annotations

from app.models.schemas import FinalSummary, IntervalStat, TestRequest


class ResultNormalizer:
    def normalize(self, request: TestRequest, intervals: list[IntervalStat]) -> FinalSummary:
        if not intervals:
            return FinalSummary(protocol=request.protocol, duration_seconds=float(request.duration))

        last_interval = intervals[-1]
        sender = next((item for item in reversed(intervals) if item.stream_id == "sum"), last_interval)
        udp_intervals = [item for item in intervals if item.jitter_ms is not None]
        retransmit_intervals = [item for item in intervals if item.retransmits is not None]
        average_throughput = (
            sum(item.throughput_mbps or 0 for item in intervals) / len(intervals)
            if intervals
            else None
        )
        return FinalSummary(
            average_throughput_mbps=round(average_throughput, 3) if average_throughput is not None else None,
            total_transfer_bytes=sender.bytes_transferred or last_interval.bytes_transferred,
            protocol=request.protocol,
            duration_seconds=last_interval.end,
            jitter_ms=udp_intervals[-1].jitter_ms if udp_intervals else None,
            packet_loss_percent=udp_intervals[-1].loss_percent if udp_intervals else None,
            retransmits=sum(item.retransmits or 0 for item in retransmit_intervals) if retransmit_intervals else None,
            sender_mbps=sender.throughput_mbps,
            receiver_mbps=last_interval.throughput_mbps,
        )
