import sqlite3

DB_NAME = "securebiobin.db"

test_data = [
    ("2026-06-05 09:00:00", 20, 24.0, 45.0, 1200, "DRY", "LOCKED", "INACTIVE", "Normal monitoring"),
    ("2026-06-05 09:10:00", 35, 24.8, 47.0, 1250, "DRY", "LOCKED", "INACTIVE", "Normal monitoring"),
    ("2026-06-05 09:20:00", 50, 25.6, 49.0, 1300, "DRY", "LOCKED", "INACTIVE", "Fill level increasing"),
    ("2026-06-05 09:30:00", 65, 26.5, 52.0, 1350, "DRY", "LOCKED", "INACTIVE", "Monitoring required"),
    ("2026-06-05 09:40:00", 79, 27.4, 55.0, 1400, "DRY", "LOCKED", "INACTIVE", "Near collection threshold"),
    ("2026-06-05 09:50:00", 80, 28.2, 58.0, 1450, "DRY", "LOCKED", "INACTIVE", "Collection required: bin is 80% full or above"),
    ("2026-06-05 10:00:00", 86, 30.5, 61.0, 1500, "DRY", "LOCKED", "INACTIVE", "Temperature risk detected"),
    ("2026-06-05 10:10:00", 88, 31.8, 68.0, 3200, "WET", "LOCKED", "ACTIVE", "Leakage detected: quarantine active"),
    ("2026-06-05 10:20:00", 88, 32.2, 72.0, 3500, "WET", "LOCKED", "ACTIVE", "Disposal suspended due to quarantine"),
    ("2026-06-05 10:30:00", 40, 27.5, 56.0, 1500, "DRY", "LOCKED", "INACTIVE", "Bin emptied and quarantine reset"),
    ("2026-06-05 10:40:00", 22, 25.0, 48.0, 1200, "DRY", "LOCKED", "INACTIVE", "Normal monitoring resumed"),
]

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

cursor.execute("DELETE FROM telemetry")

cursor.executemany("""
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
""", test_data)

security_data = [
    ("2026-06-05 09:05:00", "01 02 03 04", "Access Granted", "Success", "Seeded RFID Log"),
    ("2026-06-05 09:06:00", "01 02 03 04", "Auto Locked", "Success", "Seeded RFID Log"),
    ("2026-06-05 09:15:00", "AA BB CC DD", "Access Denied", "Rejected", "Seeded RFID Log"),
    ("2026-06-05 09:25:00", "01 02 03 04", "Access Granted", "Success", "Seeded RFID Log"),
    ("2026-06-05 09:27:00", "01 02 03 04", "Auto Locked", "Success", "Seeded RFID Log"),
    ("2026-06-05 09:40:00", "EE FF GG HH", "Access Denied", "Rejected", "Seeded RFID Log"),
    ("2026-06-05 10:00:00", "01 02 03 04", "Access Granted", "Success", "Seeded RFID Log"),
    ("2026-06-05 10:10:00", "SYSTEM", "Quarantine Lock", "Success", "Seeded RFID Log"),
    ("2026-06-05 10:15:00", "AA BB CC DD", "Access Denied", "Rejected", "Seeded RFID Log"),
    ("2026-06-05 10:30:00", "01 02 03 04", "Access Granted", "Success", "Seeded RFID Log"),
    ("2026-06-05 10:31:00", "01 02 03 04", "Auto Locked", "Success", "Seeded RFID Log"),
    ("2026-06-05 10:45:00", "01 02 03 04", "Access Granted", "Success", "Seeded RFID Log")
]

cursor.execute("DELETE FROM security_logs")

cursor.executemany("""
    INSERT INTO security_logs (
        timestamp,
        card_uid,
        action,
        status,
        source
    )
    VALUES (?, ?, ?, ?, ?)
""", security_data)

conn.commit()
conn.close()

print("Telemetry and RFID security data inserted successfully.")