from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

SCHEMA = """
CREATE TABLE IF NOT EXISTS metrics (
 timestamp TEXT NOT NULL, site TEXT NOT NULL, bandwidth_mbps REAL NOT NULL,
 latency_ms REAL NOT NULL, packet_loss_pct REAL NOT NULL, uptime_pct REAL NOT NULL,
 traffic_mbps REAL NOT NULL, utilization_pct REAL NOT NULL, scenario TEXT NOT NULL,
 data_source TEXT NOT NULL DEFAULT 'SIMULATED', PRIMARY KEY(timestamp, site)
);
CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics(timestamp);
"""


class MetricsStore:
    def __init__(self, path: str | Path = "data/observability.db"):
        self.path = str(path)
        self._memory_connection = None
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self):
        if self.path == ":memory:":
            if self._memory_connection is None:
                self._memory_connection = sqlite3.connect(":memory:", timeout=10)
            return self._memory_connection
        return sqlite3.connect(self.path, timeout=10)

    def save_metrics(self, frame: pd.DataFrame) -> int:
        if frame.empty:
            return 0
        expected = ["timestamp", "site", "bandwidth_mbps", "latency_ms", "packet_loss_pct", "uptime_pct", "traffic_mbps", "utilization_pct", "scenario", "data_source"]
        missing = set(expected) - set(frame.columns)
        if missing:
            raise ValueError(f"Missing metric columns: {', '.join(sorted(missing))}")
        rows = frame[expected].copy()
        rows["timestamp"] = pd.to_datetime(rows["timestamp"], utc=True).astype(str)
        with self._connect() as conn:
            conn.executemany("INSERT OR REPLACE INTO metrics VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows.itertuples(index=False, name=None))
        return len(rows)

    def load_metrics(self, limit: int = 20000) -> pd.DataFrame:
        with self._connect() as conn:
            return pd.read_sql_query("SELECT * FROM (SELECT * FROM metrics ORDER BY timestamp DESC LIMIT ?) ORDER BY timestamp", conn, params=(limit,), parse_dates=["timestamp"])

    def clear(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM metrics")
