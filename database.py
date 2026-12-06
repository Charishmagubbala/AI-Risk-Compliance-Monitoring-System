import sqlite3
import json
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "risk_compliance.db"

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            total_records INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_id INTEGER NOT NULL,
            transaction_id TEXT,
            transaction_date TEXT,
            vendor TEXT,
            amount REAL,
            department TEXT,
            payment_method TEXT,
            invoice_id TEXT,
            approved_by TEXT,
            risk_score INTEGER,
            risk_level TEXT,
            risk_reasons TEXT,
            ml_anomaly INTEGER DEFAULT 0,
            data_quality_issues TEXT,
            FOREIGN KEY(batch_id) REFERENCES batches(id)
        );
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_time TEXT NOT NULL,
            event_type TEXT NOT NULL,
            details TEXT NOT NULL
        );
        """)

def save_analysis(filename, result):
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO batches(filename, uploaded_at, total_records) VALUES (?, ?, ?)",
            (filename, datetime.utcnow().isoformat(timespec="seconds") + "Z", len(result["records"]))
        )
        batch_id = cur.lastrowid
        for r in result["records"]:
            conn.execute("""
                INSERT INTO transactions(
                    batch_id, transaction_id, transaction_date, vendor, amount, department,
                    payment_method, invoice_id, approved_by, risk_score, risk_level,
                    risk_reasons, ml_anomaly, data_quality_issues
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                batch_id, r["transaction_id"], r["transaction_date"], r["vendor"], r["amount"],
                r["department"], r["payment_method"], r["invoice_id"], r["approved_by"],
                r["risk_score"], r["risk_level"], json.dumps(r["risk_reasons"]),
                int(r["ml_anomaly"]), json.dumps(r["data_quality_issues"])
            ))
        conn.execute(
            "INSERT INTO audit_logs(event_time, event_type, details) VALUES (?, ?, ?)",
            (datetime.utcnow().isoformat(timespec="seconds") + "Z", "CSV_ANALYSIS",
             f"Analysed {len(result['records'])} rows from {filename}; batch_id={batch_id}")
        )
        return batch_id

def get_dashboard_data():
    with connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        high = conn.execute("SELECT COUNT(*) FROM transactions WHERE risk_level='High'").fetchone()[0]
        medium = conn.execute("SELECT COUNT(*) FROM transactions WHERE risk_level='Medium'").fetchone()[0]
        low = conn.execute("SELECT COUNT(*) FROM transactions WHERE risk_level='Low'").fetchone()[0]
        batches = conn.execute("SELECT * FROM batches ORDER BY id DESC LIMIT 8").fetchall()
        recent = conn.execute("SELECT * FROM transactions ORDER BY id DESC LIMIT 8").fetchall()
    return {"total": total, "high": high, "medium": medium, "low": low,
            "batches": [dict(x) for x in batches], "recent": [row_to_dict(x) for x in recent]}

def row_to_dict(row):
    d = dict(row)
    for key in ("risk_reasons", "data_quality_issues"):
        try:
            d[key] = json.loads(d[key] or "[]")
        except (TypeError, json.JSONDecodeError):
            d[key] = []
    return d

def get_transactions(batch_id=None):
    with connect() as conn:
        if batch_id:
            rows = conn.execute("SELECT * FROM transactions WHERE batch_id=? ORDER BY risk_score DESC, id DESC", (batch_id,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM transactions ORDER BY risk_score DESC, id DESC").fetchall()
    return [row_to_dict(x) for x in rows]

def get_audit_logs():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 100").fetchall()
    return [dict(x) for x in rows]
