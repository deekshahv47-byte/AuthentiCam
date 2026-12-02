import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path("data/authenticam.db")


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                review_priority TEXT NOT NULL,
                review_score INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                result_json TEXT NOT NULL
            )
        """)


def save_scan(result: dict[str, Any]) -> int:
    with _connect() as conn:
        cur = conn.execute(
            """INSERT INTO scans
            (filename, sha256, review_priority, review_score, result_json)
            VALUES (?, ?, ?, ?, ?)""",
            (result["filename"], result["sha256"], result["review_priority"],
             result["review_score"], json.dumps(result)),
        )
        return int(cur.lastrowid)


def recent_scans(limit: int = 50):
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, filename, sha256, review_priority, review_score, created_at "
            "FROM scans ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def get_scan(scan_id: int):
    with _connect() as conn:
        row = conn.execute("SELECT result_json FROM scans WHERE id = ?", (scan_id,)).fetchone()
    return json.loads(row["result_json"]) if row else None


def delete_scan(scan_id: int) -> bool:
    with _connect() as conn:
        cur = conn.execute("DELETE FROM scans WHERE id = ?", (scan_id,))
        return cur.rowcount > 0


def clear_history() -> int:
    with _connect() as conn:
        cur = conn.execute("DELETE FROM scans")
        return int(cur.rowcount)


def scan_statistics() -> dict[str, Any]:
    with _connect() as conn:
        row = conn.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN review_priority='HIGH' THEN 1 ELSE 0 END) AS high_priority,
                   COUNT(DISTINCT sha256) AS unique_files
            FROM scans
        """).fetchone()
    return {"total": int(row["total"] or 0), "high_priority": int(row["high_priority"] or 0),
            "unique_files": int(row["unique_files"] or 0)}
