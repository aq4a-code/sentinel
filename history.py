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

def _approvals_conn():
    conn = sqlite3.connect(DB)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS approvals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT,
            action TEXT,
            root_cause TEXT,
            status TEXT
        )"""
    )
    return conn


def request_approval(action, root_cause):
    conn = _approvals_conn()
    cur = conn.execute(
        "INSERT INTO approvals (time, action, root_cause, status) VALUES (?,?,?,?)",
        (time.strftime("%Y-%m-%d %H:%M:%S"), action, root_cause, "pending"),
    )
    conn.commit()
    approval_id = cur.lastrowid
    conn.close()
    return approval_id


def get_pending():
    conn = _approvals_conn()
    row = conn.execute(
        "SELECT id, time, action, root_cause FROM approvals WHERE status = 'pending' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return row


def set_decision(approval_id, status):
    conn = _approvals_conn()
    conn.execute("UPDATE approvals SET status = ? WHERE id = ?", (status, approval_id))
    conn.commit()
    conn.close()


def get_status(approval_id):
    conn = _approvals_conn()
    row = conn.execute("SELECT status FROM approvals WHERE id = ?", (approval_id,)).fetchone()
    conn.close()
    return row[0] if row else None