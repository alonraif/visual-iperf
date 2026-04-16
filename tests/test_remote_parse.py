from fastapi.testclient import TestClient

from app.main import app


def test_remote_parse_endpoint_returns_parsed_intervals_and_command():
    payload = {
        "server": "example.com",
        "port": 5201,
        "protocol": "udp",
        "duration": 10,
        "bitrate": "100M",
        "parallel_streams": 1,
        "reverse": False,
        "bidirectional": False,
        "get_server_output": True,
        "omit_seconds": 0,
        "report_interval": 1,
        "bind_address": None,
        "tcp_window": None,
        "mss": None,
        "ip_version": "any",
        "extra_arguments": "",
        "label": None,
        "case_number": None,
        "notes": None,
        "raw_client_output": "\n".join([
            "[  5]   0.00-1.00   sec  11.9 MBytes   100 Mbits/sec  0.123 ms  0/8500 (0%)",
            "[  5]   1.00-2.00   sec  11.9 MBytes   100 Mbits/sec  0.120 ms  0/8500 (0%)",
            "iperf Done.",
        ]),
        "raw_server_output": "\n".join([
            "Server output:",
            "[  5]   0.00-2.00   sec  23.8 MBytes   100 Mbits/sec  0.122 ms  0/8500 (0%)  receiver",
        ]),
    }

    with TestClient(app) as client:
        response = client.post("/api/remote/parse", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["command"][:5] == ["iperf3", "-c", "example.com", "-p", "5201"]
    assert any("-u" == item for item in body["command"])
    assert len(body["intervals"]) == 2
    assert body["summary"]["average_throughput_mbps"] == 100.0
    assert body["server_summary"] is not None
    assert body["server_output_text"].startswith("Server output:")
