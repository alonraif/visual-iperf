from app.parsers.realtime_output import RealtimeOutputParser
from app.models.schemas import TestRequest


def test_parses_tcp_interval():
    parser = RealtimeOutputParser()
    interval = parser.parse_interval("[  5]   0.00-1.00   sec  1.10 MBytes  9.22 Mbits/sec  0")

    assert interval is not None
    assert round(interval.throughput_mbps, 2) == 9.22
    assert interval.retransmits == 0


def test_parses_udp_interval():
    parser = RealtimeOutputParser()
    interval = parser.parse_interval("[  5]   0.00-1.00   sec  11.9 MBytes   100 Mbits/sec  0.123 ms  0/8500 (0%)")

    assert interval is not None
    assert interval.jitter_ms == 0.123
    assert interval.loss_percent == 0.0
    assert interval.total_packets == 8500


def test_parses_udp_interval_without_jitter_as_datagrams_not_retransmits():
    parser = RealtimeOutputParser()
    interval = parser.parse_interval("[  5]   0.00-1.00   sec  11.9 MBytes   100 Mbits/sec  8656")

    assert interval is not None
    assert interval.retransmits == 8656
    assert interval.jitter_ms is None


def test_parses_bidir_tcp_interval():
    parser = RealtimeOutputParser()
    interval = parser.parse_interval("[  5][TX-C]   0.00-1.00   sec  1.10 MBytes  9.22 Mbits/sec  0")

    assert interval is not None
    assert interval.stream_id == "5-tx-c"
    assert round(interval.throughput_mbps, 2) == 9.22
    assert interval.retransmits == 0


def test_parses_bidir_udp_interval():
    parser = RealtimeOutputParser()
    interval = parser.parse_interval("[  5][RX-C]   0.00-1.00   sec  11.9 MBytes   100 Mbits/sec  0.123 ms  0/8500 (0%)")

    assert interval is not None
    assert interval.stream_id == "5-rx-c"
    assert interval.jitter_ms == 0.123
    assert interval.loss_percent == 0.0


def test_extracts_server_output_block():
    parser = RealtimeOutputParser()
    output = parser.extract_server_output(
        [
            "[ ID] Interval           Transfer     Bitrate         Jitter    Lost/Total Datagrams",
            "iperf Done.",
            "Server output:",
            "[  5]   0.00-10.00  sec   119 MBytes   100 Mbits/sec  0.123 ms  0/8500 (0%)  receiver",
        ]
    )

    assert "Server output:" in output
    assert "receiver" in output


def test_summary_line_is_not_treated_as_live_interval():
    parser = RealtimeOutputParser()

    assert parser.parse_interval("[  5]   0.00-10.00   sec  119 MBytes  100 Mbits/sec  0.123 ms  0/8500 (0%)  receiver") is None
    parsed = parser.parse_summary_line("[  5]   0.00-10.00   sec  119 MBytes  100 Mbits/sec  0.123 ms  0/8500 (0%)  receiver")

    assert parsed is not None
    assert parsed["role"] == "receiver"


def test_parses_server_summary_block():
    parser = RealtimeOutputParser()
    request = TestRequest(server="example.com", protocol="udp")
    summary = parser.parse_server_summary(
        request,
        "\n".join(
            [
                "Server output:",
                "[  5]   0.00-10.00  sec   119 MBytes   100 Mbits/sec  0.123 ms  0/8500 (0%)  sender",
                "[  5]   0.00-10.00  sec   118 MBytes   99.1 Mbits/sec  0.321 ms  4/8500 (0.047%)  receiver",
            ]
        ),
    )

    assert summary is not None
    assert round(summary.average_throughput_mbps, 1) == 99.1
    assert summary.jitter_ms == 0.321
    assert round(summary.packet_loss_percent, 3) == 0.047
    assert round(summary.sender_mbps, 1) == 100.0
    assert round(summary.receiver_mbps, 1) == 99.1


def test_builds_summary_from_receiver_entries():
    parser = RealtimeOutputParser()
    request = TestRequest(server="example.com", protocol="udp")
    parsed_entries = [
        parser.parse_summary_line("[  5]   0.00-20.00  sec   238 MBytes   100 Mbits/sec  0.321 ms  4/17000 (0.024%)  receiver"),
    ]

    summary = parser.build_summary_from_entries(request, [entry for entry in parsed_entries if entry is not None])

    assert summary is not None
    assert round(summary.average_throughput_mbps, 1) == 100.0
    assert summary.jitter_ms == 0.321
    assert round(summary.packet_loss_percent, 3) == 0.024


def test_parses_server_interval_series_from_text():
    parser = RealtimeOutputParser()
    intervals = parser.parse_intervals_from_text(
        "\n".join(
            [
                "Server output:",
                "[  5]   0.00-1.00   sec  2.68 MBytes  22.5 Mbits/sec  0.539 ms  6022/7966 (76%)",
                "[  5]   1.00-2.00   sec  2.17 MBytes  18.2 Mbits/sec  0.508 ms  7060/8632 (82%)",
                "[  5]   0.00-10.08  sec  22.2 MBytes  18.5 Mbits/sec  0.850 ms  70233/86310 (81%)  receiver",
            ]
        )
    )

    assert len(intervals) == 2
    assert round(intervals[0].jitter_ms, 3) == 0.539
    assert intervals[0].loss_percent == 76.0
    assert round(intervals[1].throughput_mbps, 1) == 18.2
