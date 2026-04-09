from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, UTC
from pathlib import Path
from typing import Iterable, Optional

from .models import Alert, Sensor, SensorReading


class DatabaseManager:
    """Encapsula el acceso concurrente a SQLite y expone operaciones del dominio."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sensors (
                    sensor_id TEXT PRIMARY KEY,
                    zone TEXT NOT NULL,
                    crop_type TEXT NOT NULL,
                    min_threshold REAL NOT NULL,
                    max_threshold REAL NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS nodes (
                    node_id TEXT PRIMARY KEY,
                    role TEXT NOT NULL,
                    status TEXT NOT NULL,
                    last_sync TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS readings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sensor_id TEXT NOT NULL,
                    moisture REAL NOT NULL,
                    temperature REAL NOT NULL,
                    battery REAL NOT NULL,
                    timestamp TEXT NOT NULL,
                    source_node TEXT NOT NULL,
                    FOREIGN KEY(sensor_id) REFERENCES sensors(sensor_id)
                );

                CREATE INDEX IF NOT EXISTS idx_readings_sensor_time
                ON readings(sensor_id, timestamp DESC);

                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sensor_id TEXT NOT NULL,
                    zone TEXT NOT NULL,
                    level TEXT NOT NULL,
                    message TEXT NOT NULL,
                    reading_id INTEGER,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY(sensor_id) REFERENCES sensors(sensor_id),
                    FOREIGN KEY(reading_id) REFERENCES readings(id)
                );

                CREATE TABLE IF NOT EXISTS metrics (
                    key TEXT PRIMARY KEY,
                    value INTEGER NOT NULL
                );
                """
            )

    def seed_nodes(self) -> None:
        with self._connect() as conn:
            for node_id, role in [("node-a", "primary"), ("node-b", "replica"), ("node-c", "replica")]:
                conn.execute(
                    """
                    INSERT INTO nodes(node_id, role, status, last_sync)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(node_id) DO UPDATE SET role=excluded.role, status=excluded.status, last_sync=excluded.last_sync
                    """,
                    (node_id, role, "online", datetime.now(UTC).isoformat()),
                )

    def upsert_sensor(self, sensor: Sensor) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sensors(sensor_id, zone, crop_type, min_threshold, max_threshold, enabled)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(sensor_id) DO UPDATE SET
                    zone=excluded.zone,
                    crop_type=excluded.crop_type,
                    min_threshold=excluded.min_threshold,
                    max_threshold=excluded.max_threshold,
                    enabled=excluded.enabled
                """,
                (
                    sensor.sensor_id,
                    sensor.zone,
                    sensor.crop_type,
                    sensor.min_threshold,
                    sensor.max_threshold,
                    int(sensor.enabled),
                ),
            )

    def get_sensor(self, sensor_id: str) -> Optional[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute("SELECT * FROM sensors WHERE sensor_id = ?", (sensor_id,)).fetchone()

    def list_sensors(self) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute("SELECT * FROM sensors ORDER BY zone, sensor_id").fetchall()

    def insert_reading_transaction(self, reading: SensorReading, alerts: Iterable[Alert]) -> int:
        """
        Inserta una lectura y las alertas derivadas dentro de una transacción.
        El lock serializa la escritura y evita carreras sobre SQLite.
        """
        with self._lock:
            with self._connect() as conn:
                cur = conn.cursor()
                cur.execute("BEGIN IMMEDIATE")
                cur.execute(
                    """
                    INSERT INTO readings(sensor_id, moisture, temperature, battery, timestamp, source_node)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        reading.sensor_id,
                        reading.moisture,
                        reading.temperature,
                        reading.battery,
                        reading.timestamp.isoformat(),
                        reading.source_node,
                    ),
                )
                reading_id = cur.lastrowid
                for alert in alerts:
                    cur.execute(
                        """
                        INSERT INTO alerts(sensor_id, zone, level, message, reading_id, timestamp)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            alert.sensor_id,
                            alert.zone,
                            alert.level,
                            alert.message,
                            reading_id,
                            alert.timestamp.isoformat(),
                        ),
                    )
                cur.execute(
                    """
                    INSERT INTO metrics(key, value) VALUES('processed_events', 1)
                    ON CONFLICT(key) DO UPDATE SET value = value + 1
                    """
                )
                conn.commit()
        return int(reading_id)

    def get_recent_readings(self, sensor_id: str, limit: int = 10) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute(
                """
                SELECT id, sensor_id, moisture, temperature, battery, timestamp, source_node
                FROM readings
                WHERE sensor_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (sensor_id, limit),
            ).fetchall()

    def get_recent_alerts(self, limit: int = 10) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute(
                """
                SELECT id, sensor_id, zone, level, message, reading_id, timestamp
                FROM alerts
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

    def get_summary(self) -> dict:
        with self._connect() as conn:
            sensor_count = conn.execute("SELECT COUNT(*) FROM sensors").fetchone()[0]
            reading_count = conn.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
            alert_count = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
            processed_events = conn.execute(
                "SELECT COALESCE((SELECT value FROM metrics WHERE key = 'processed_events'), 0)"
            ).fetchone()[0]
        return {
            "sensor_count": sensor_count,
            "reading_count": reading_count,
            "alert_count": alert_count,
            "processed_events": processed_events,
        }
