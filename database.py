import sqlite3
from datetime import datetime

DB_NAME = "securebiobin.db"


def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            fill_level INTEGER,
            temperature REAL,
            humidity REAL,
            moisture_value INTEGER,
            moisture_status TEXT,
            lock_status TEXT,
            quarantine_status TEXT,
            action_required TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS security_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            card_uid TEXT,
            action TEXT,
            status TEXT,
            source TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_telemetry(data):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO telemetry (
            timestamp,
            fill_level,
            temperature,
            humidity,
            moisture_value,
            moisture_status,
            lock_status,
            quarantine_status,
            action_required
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        data.get("fill_level", 0),
        data.get("temperature", 0),
        data.get("humidity", 0),
        data.get("moisture_value", 0),
        data.get("moisture_status", ""),
        data.get("lock_status", ""),
        data.get("quarantine_status", ""),
        data.get("action_required", "")
    ))

    conn.commit()
    conn.close()


def save_security_log(data):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO security_logs (
            timestamp,
            card_uid,
            action,
            status,
            source
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        data.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        data.get("card_uid", ""),
        data.get("action", ""),
        data.get("status", ""),
        data.get("source", "Seeded RFID Log")
    ))

    conn.commit()
    conn.close()


def get_latest_telemetry():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM telemetry
        ORDER BY id DESC
        LIMIT 1
    """)

    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)

    return {
        "fill_level": 0,
        "temperature": 0,
        "humidity": 0,
        "moisture_value": 0,
        "moisture_status": "Waiting",
        "lock_status": "Waiting",
        "quarantine_status": "Waiting",
        "action_required": "Awaiting live telemetry"
    }


def get_recent_telemetry(limit=20):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM telemetry
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows][::-1]


def get_recent_security_logs(limit=20):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM security_logs
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]
def get_latest_security_log():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM security_logs
        ORDER BY id DESC
        LIMIT 1
    """)

    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)

    return None

def get_security_summary():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*) FROM security_logs
        WHERE status = 'Success'
    """)
    authorised = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM security_logs
        WHERE status = 'Rejected'
    """)
    denied = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM security_logs
        WHERE action = 'Auto Locked'
    """)
    locked = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM security_logs
        WHERE action = 'Quarantine Lock'
    """)
    quarantine = cursor.fetchone()[0]

    conn.close()

    return {
        "authorised": authorised,
        "denied": denied,
        "locked": locked,
        "quarantine": quarantine
    }

def get_analytics_summary():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*) FROM telemetry
        WHERE fill_level >= 80
    """)
    collection_required = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM telemetry
        WHERE temperature >= 30
    """)
    temperature_risk = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM telemetry
        WHERE quarantine_status = 'ACTIVE'
           OR moisture_status IN ('WET', 'LEAK', 'LEAKAGE')
    """)
    leakage_quarantine = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM security_logs
        WHERE status = 'Rejected'
    """)
    unauthorised_access = cursor.fetchone()[0]

    conn.close()

    return {
        "collection_required": collection_required,
        "temperature_risk": temperature_risk,
        "leakage_quarantine": leakage_quarantine,
        "unauthorised_access": unauthorised_access
    }

def get_report_summary():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM telemetry
        WHERE fill_level >= 80
    """)
    collection_reports = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM security_logs
    """)
    rfid_events = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM telemetry
        WHERE quarantine_status = 'ACTIVE'
           OR moisture_status IN ('WET', 'LEAK', 'LEAKAGE')
    """)
    quarantine_events = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM security_logs
        WHERE status = 'Rejected'
    """)
    security_alerts = cursor.fetchone()[0]

    conn.close()

    return {
        "collection_reports": collection_reports,
        "rfid_events": rfid_events,
        "quarantine_events": quarantine_events,
        "security_alerts": security_alerts,
        "system_status": "Active"
    }