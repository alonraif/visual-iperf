from app.models.schemas import TestRequest
from app.services.command_builder import CommandBuilder


def test_builds_expected_command():
    request = TestRequest(
        server="example.com",
        port=5202,
        protocol="udp",
        duration=15,
        bitrate="25M",
        parallel_streams=3,
        reverse=False,
        bidirectional=True,
        get_server_output=True,
        omit_seconds=2,
        report_interval=1,
        bind_address="0.0.0.0",
        tcp_window="256K",
        mss=1200,
        ip_version="4",
        extra_arguments="--json",
    )

    command = CommandBuilder().build("/usr/bin/iperf3", request)

    assert command == [
        "/usr/bin/iperf3",
        "--forceflush",
        "-c",
        "example.com",
        "-p",
        "5202",
        "-u",
        "-t",
        "15",
        "-b",
        "25M",
        "-P",
        "3",
        "--bidir",
        "--get-server-output",
        "-O",
        "2",
        "-i",
        "1",
        "-B",
        "0.0.0.0",
        "-w",
        "256K",
        "-M",
        "1200",
        "-4",
    ]
