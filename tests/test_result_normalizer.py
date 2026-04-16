from app.models.schemas import IntervalStat, TestRequest
from app.parsers.result_normalizer import ResultNormalizer


def test_normalizes_interval_summary():
    request = TestRequest(server="example.com", protocol="tcp", duration=10)
    intervals = [
        IntervalStat(start=0, end=1, seconds=1, throughput_mbps=10, bytes_transferred=1000, raw_line=""),
        IntervalStat(start=1, end=2, seconds=1, throughput_mbps=12, bytes_transferred=2000, retransmits=1, raw_line=""),
    ]

    summary = ResultNormalizer().normalize(request, intervals)

    assert summary.average_throughput_mbps == 11.0
    assert summary.total_transfer_bytes == 2000
    assert summary.retransmits == 1
