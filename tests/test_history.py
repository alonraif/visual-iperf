from fastapi.testclient import TestClient

from app.main import app


def test_clear_history_endpoint_removes_saved_records():
    with TestClient(app) as client:
        repository = client.app.state.services["repository"]
        with repository._connect() as connection:
            connection.execute(
                "INSERT INTO test_results (test_id, started_at, completed_at, server, protocol, port, duration, label, case_number, notes, state, average_throughput_mbps, packet_loss_percent, jitter_ms, retransmits, result_json_path, result_csv_path, result_payload) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "clear-test-1",
                    "2026-04-16T00:00:00",
                    "2026-04-16T00:00:05",
                    "example.com",
                    "tcp",
                    5201,
                    10,
                    "clear",
                    "case1",
                    "notes",
                    "completed",
                    100.0,
                    0.0,
                    0.0,
                    0,
                    None,
                    None,
                    "{}",
                ),
            )

        response = client.get("/api/history")
        assert response.status_code == 200
        assert len(response.json()) >= 1

        response = client.delete("/api/history")
        assert response.status_code == 200
        assert response.json()["message"] == "History cleared"

        response = client.get("/api/history")
        assert response.status_code == 200
        assert response.json() == []
