from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from app.models.schemas import HistoryRecord, TestResult


class HistoryRepository:
    def __init__(self, sqlite_path: Path) -> None:
        self.sqlite_path = sqlite_path
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.sqlite_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS test_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_id TEXT NOT NULL UNIQUE,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    server TEXT NOT NULL,
                    protocol TEXT NOT NULL,
                    port INTEGER NOT NULL,
                    duration INTEGER NOT NULL,
                    label TEXT,
                    case_number TEXT,
                    notes TEXT,
                    state TEXT NOT NULL,
                    average_throughput_mbps REAL,
                    packet_loss_percent REAL,
                    jitter_ms REAL,
                    retransmits INTEGER,
                    result_json_path TEXT,
                    result_csv_path TEXT,
                    result_payload TEXT NOT NULL
                )
                """
            )

    def save_result(self, result: TestResult) -> None:
        payload = result.model_dump(mode="json")
        summary = result.summary
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO test_results (
                    test_id, started_at, completed_at, server, protocol, port, duration,
                    label, case_number, notes, state, average_throughput_mbps,
                    packet_loss_percent, jitter_ms, retransmits, result_json_path,
                    result_csv_path, result_payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(test_id) DO UPDATE SET
                    completed_at=excluded.completed_at,
                    state=excluded.state,
                    average_throughput_mbps=excluded.average_throughput_mbps,
                    packet_loss_percent=excluded.packet_loss_percent,
                    jitter_ms=excluded.jitter_ms,
                    retransmits=excluded.retransmits,
                    result_json_path=excluded.result_json_path,
                    result_csv_path=excluded.result_csv_path,
                    result_payload=excluded.result_payload
                """,
                (
                    result.test_id,
                    result.started_at.isoformat(),
                    result.completed_at.isoformat() if result.completed_at else None,
                    result.request.server,
                    result.request.protocol,
                    result.request.port,
                    result.request.duration,
                    result.request.label,
                    result.request.case_number,
                    result.request.notes,
                    result.state,
                    summary.average_throughput_mbps if summary else None,
                    summary.packet_loss_percent if summary else None,
                    summary.jitter_ms if summary else None,
                    summary.retransmits if summary else None,
                    str(result.saved_json_path) if result.saved_json_path else None,
                    str(result.saved_csv_path) if result.saved_csv_path else None,
                    json.dumps(payload),
                ),
            )

    def list_results(self, query: str | None = None) -> list[HistoryRecord]:
        sql = """
            SELECT id, test_id, started_at, server, protocol, port, duration, label,
                   case_number, state, average_throughput_mbps, packet_loss_percent,
                   jitter_ms, retransmits, result_json_path, result_csv_path
            FROM test_results
        """
        params: list[Any] = []
        if query:
            sql += """
                WHERE server LIKE ? OR IFNULL(label, '') LIKE ? OR IFNULL(case_number, '') LIKE ?
            """
            needle = f"%{query}%"
            params.extend([needle, needle, needle])
        sql += " ORDER BY datetime(started_at) DESC LIMIT 200"
        with self._connect() as connection:
            rows = connection.execute(sql, params).fetchall()
        return [
            HistoryRecord(
                id=row["id"],
                test_id=row["test_id"],
                started_at=datetime.fromisoformat(row["started_at"]),
                server=row["server"],
                protocol=row["protocol"],
                port=row["port"],
                duration=row["duration"],
                label=row["label"],
                case_number=row["case_number"],
                state=row["state"],
                average_throughput_mbps=row["average_throughput_mbps"],
                packet_loss_percent=row["packet_loss_percent"],
                jitter_ms=row["jitter_ms"],
                retransmits=row["retransmits"],
                result_json_path=row["result_json_path"],
                result_csv_path=row["result_csv_path"],
            )
            for row in rows
        ]

    def delete_all(self) -> None:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT result_json_path, result_csv_path FROM test_results"
            ).fetchall()
            for row in rows:
                for path_key in ("result_json_path", "result_csv_path"):
                    path_value = row[path_key]
                    if path_value:
                        try:
                            Path(path_value).unlink(missing_ok=True)
                        except OSError:
                            pass
            connection.execute("DELETE FROM test_results")

    def get_result_payload(self, test_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT result_payload FROM test_results WHERE test_id = ?",
                (test_id,),
            ).fetchone()
        if not row:
            return None
        return json.loads(row["result_payload"])
