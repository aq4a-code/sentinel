import sqlite3
import json
import time

DB = "sentinel.db"


def _conn():
    conn = sqlite3.connect(DB)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT,
            cpu REAL,
            latency REAL,
            root_cause TEXT,
            action TEXT,
            approved INTEGER,
            recovered INTEGER,
            details TEXT
        )"""
    )
    return conn


def save_incident(cpu, latency, diagnosis, approved, recovered):
    conn = _conn()
    conn.execute(
        "INSERT INTO incidents (time, cpu, latency, root_cause, action, approved, recovered, details) VALUES (?,?,?,?,?,?,?,?)",
        (
            time.strftime("%Y-%m-%d %H:%M:%S"),
            cpu,
            latency,
            diagnosis.get("root_cause"),
            diagnosis.get("recommended_action"),
            int(approved),
            int(recovered),
            json.dumps(diagnosis),
        ),
    )
    conn.commit()
    conn.close()


def get_incidents():
    conn = _conn()
    rows = conn.execute(
        "SELECT time, cpu, latency, root_cause, action, approved, recovered FROM incidents ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return rows