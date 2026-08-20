from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DB_PATH = Path(os.environ.get("BTC_DB_PATH", DATA_DIR / "usage-v3.sqlite3"))


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def db_connection() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_database() -> None:
    with db_connection() as database:
        database.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                participant_code TEXT NOT NULL,
                record_type TEXT NOT NULL CHECK(record_type IN ('self_test','synthetic','approved_participant')),
                local_storage_ack INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                pre_answers TEXT NOT NULL,
                pre_score INTEGER NOT NULL,
                app_version TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                image_id TEXT NOT NULL,
                attempt_no INTEGER NOT NULL,
                transform_type TEXT NOT NULL,
                severity REAL NOT NULL,
                parameters_json TEXT NOT NULL,
                affected_area_percent REAL,
                original_label TEXT NOT NULL,
                original_confidence REAL NOT NULL,
                current_label TEXT NOT NULL,
                current_confidence REAL NOT NULL,
                baseline_class_confidence REAL NOT NULL,
                confidence_drop_pp REAL NOT NULL,
                prediction_changed INTEGER NOT NULL,
                high_confidence_change INTEGER NOT NULL,
                elapsed_ms INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS feedback (
                session_id TEXT PRIMARY KEY REFERENCES sessions(id) ON DELETE CASCADE,
                submitted_at TEXT NOT NULL,
                sus_answers TEXT NOT NULL,
                sus_score REAL NOT NULL,
                post_answers TEXT NOT NULL,
                post_score INTEGER NOT NULL,
                requirement_answers TEXT NOT NULL,
                most_useful TEXT NOT NULL,
                confusing TEXT NOT NULL,
                suggestion TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_attempt_session ON attempts(session_id);
            CREATE INDEX IF NOT EXISTS idx_attempt_transform ON attempts(transform_type);
            """
        )
