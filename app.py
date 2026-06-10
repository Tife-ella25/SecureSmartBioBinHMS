from flask import Flask, render_template, request, redirect, url_for, session, jsonify, Response
import paho.mqtt.client as mqtt
import json
import csv
import io
import sqlite3
import smtplib
from email.message import EmailMessage
from database import (
    init_db,
    save_telemetry,
    save_security_log,
    get_latest_telemetry,
    get_recent_telemetry,
    get_recent_security_logs,
    get_latest_security_log,
    get_security_summary,
    get_analytics_summary,
    get_report_summary
)
app = Flask(__name__)
app.secret_key = "secure-smart-biobin-secret-key"

MQTT_BROKER = "cface5f727174d768e17c65c54f45ebd.s1.eu.hivemq.cloud"
MQTT_PORT = 8883

MQTT_USERNAME = "securebiobin"
MQTT_PASSWORD = "SecureBioBin2026!"

MQTT_TOPIC = "securebiobin/bin01/status"
MQTT_ACCESS_TOPIC = "securebiobin/bin01/access"
DB_NAME = "securebiobin.db"

USERNAME = "chidebereboluwatife@gmail.com"
PASSWORD = "securebiobin123"

GMAIL_ADDRESS = "chidebereboluwatife@gmail.com"
GMAIL_APP_PASSWORD = "pmzj qqly wjil ecvg"
ADMIN_EMAIL = "chidebereboluwatife@gmail.com"

latest_data = {
    "fill_level": 0,
    "temperature": 0,
    "humidity": 0,
    "moisture_value": 0,
    "moisture_status": "Unknown",
    "lock_status": "Unknown",
    "quarantine_status": "Unknown",
    "action_required": "Waiting",

    "quarantine_events": 0,
    "security_alerts": 0
}

    
def on_connect(client, userdata, flags, rc):
    print("Connected to HiveMQ:", rc)
    client.subscribe(MQTT_TOPIC)
    client.subscribe(MQTT_ACCESS_TOPIC)


def on_message(client, userdata, msg):
    global latest_data

    try:
        payload = json.loads(msg.payload.decode())

        print("MQTT topic received:", msg.topic)
        print("MQTT payload received:", payload)

        if msg.topic == MQTT_TOPIC:
            old_quarantine_status = latest_data.get("quarantine_status", "Unknown")

            latest_data["fill_level"] = payload.get("fill_level", 0)
            latest_data["temperature"] = payload.get("temperature", 0)
            latest_data["humidity"] = payload.get("humidity", 0)
            latest_data["moisture_value"] = payload.get("moisture_value", 0)
            latest_data["moisture_status"] = payload.get("moisture_status", "")
            latest_data["lock_status"] = payload.get("lock_status", "")
            latest_data["quarantine_status"] = payload.get("quarantine_status", "")
            latest_data["action_required"] = payload.get("action_required", "")

            if (
                old_quarantine_status != "ACTIVE"
                and latest_data["quarantine_status"] == "ACTIVE"
            ):
                latest_data["quarantine_events"] += 1

            print("Live telemetry received:", latest_data)

            previous_data = get_latest_telemetry()

            should_save = (
                previous_data is None
                or abs(float(latest_data["fill_level"]) - float(previous_data["fill_level"])) >= 5
                or abs(float(latest_data["temperature"]) - float(previous_data["temperature"])) >= 1
                or abs(float(latest_data["humidity"]) - float(previous_data["humidity"])) >= 3
                or latest_data["moisture_status"] != previous_data["moisture_status"]
                or latest_data["lock_status"] != previous_data["lock_status"]
                or latest_data["quarantine_status"] != previous_data["quarantine_status"]
                or (
                    latest_data["action_required"] != previous_data["action_required"]
                    and latest_data["action_required"] != "Continue monitoring"
                )
            )

            if should_save:
                save_telemetry(latest_data)
                print("Telemetry saved to database")
            else:
                print("No major change, telemetry not saved")

        elif msg.topic == MQTT_ACCESS_TOPIC:
            rfid_uid = payload.get("rfid_uid", "UNKNOWN")
            access_result = payload.get("access_result", "UNKNOWN")

            if access_result == "ACCESS_GRANTED":
                action = "Access Granted"
                status = "Success"

            elif access_result == "ACCESS_DENIED":
                action = "Access Denied"
                status = "Rejected"
                latest_data["security_alerts"] += 1

            else:
                action = "RFID Event"
                status = "Unknown"

            security_data = {
                "card_uid": rfid_uid,
                "action": action,
                "status": status,
                "source": "Live Wokwi RFID"
            }

            save_security_log(security_data)
            print("RFID/security log saved:", security_data)

    except Exception as e:
        print("Error processing MQTT message:", e)
            
def send_reset_email(requested_email):
    msg = EmailMessage()
    msg["Subject"] = "Secure BioBin HMS Password Reset Request"
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = ADMIN_EMAIL

    msg.set_content(f"""
A password reset request has been submitted.

Requested account email:
{requested_email}

System:
Secure Smart BioBin HMS

Action required:
The administrator should verify the account and reset access if approved.
""")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        smtp.send_message(msg)

def login_required():
    return session.get("logged_in")

@app.route("/", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        if email == USERNAME and password == PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("dashboard"))

        error = "Invalid email or password"

    return render_template("index.html", page="login", error=error)


@app.route("/dashboard")
def dashboard():
    if not login_required():
        return redirect(url_for("login"))

    return render_template(
        "index.html",
        page="dashboard",
        data=get_latest_telemetry(),
        latest_security=get_latest_security_log()
    )

@app.route("/profile")
def profile():
    if not login_required():
        return redirect(url_for("login"))

    return render_template(
        "index.html",
        page="profile",
        data=get_latest_telemetry()
    )

@app.route("/live-operations")
def live_operations():
    if not login_required():
        return redirect(url_for("login"))
    return render_template("index.html", page="live_operations", data=get_latest_telemetry())


@app.route("/ward-management")
def ward_management():
    if not login_required():
        return redirect(url_for("login"))
    return render_template("index.html", page="ward_management", data=get_latest_telemetry())


@app.route("/collection-management")
def collection_management():
    if not login_required():
        return redirect(url_for("login"))

    latest = get_latest_telemetry()
    history = get_recent_telemetry()

    return render_template(
        "index.html",
        page="collection_management",
        data=latest,
        history=history
    )

@app.route("/security-audit")
def security_audit():
    if not login_required():
        return redirect(url_for("login"))

    return render_template(
        "index.html",
        page="security_audit",
        data=get_latest_telemetry(),
        security_logs=get_recent_security_logs(),
        security_summary=get_security_summary()
    )


@app.route("/analytics")
def analytics():
    if not login_required():
        return redirect(url_for("login"))

    return render_template(
        "index.html",
        page="analytics",
        data=get_latest_telemetry(),
        history=get_recent_telemetry(),
        analytics=get_analytics_summary()
    )


@app.route("/reports")
def reports():
    if not login_required():
        return redirect(url_for("login"))

    return render_template(
        "index.html",
        page="reports",
        data=get_latest_telemetry(),
        reports=get_report_summary()
    )

@app.route("/settings")
def settings():
    if not login_required():
        return redirect(url_for("login"))
    return render_template("index.html", page="settings", data=get_latest_telemetry())

@app.route("/api/latest")
def api_latest():
    latest = get_latest_telemetry()
    latest_security = get_latest_security_log()

    alerts = []

    if latest.get("fill_level", 0) >= 80:
        alerts.append("Collection required: bin fill level is 80% or above.")

    if latest.get("quarantine_status") == "ACTIVE":
        alerts.append("Quarantine active: unsafe waste condition detected.")

    if latest.get("moisture_status") in ["WET", "LEAK", "LEAKAGE"]:
        alerts.append("Moisture/leakage risk detected.")

    if latest_security and latest_security.get("status") == "Rejected":
        alerts.append("Security alert: unauthorised RFID access attempt.")

    latest["telemetry_status"] = "Live Feed Connected"
    latest["alert_count"] = len(alerts)
    latest["alerts"] = alerts

    return jsonify(latest)

@app.route("/daily-report")
def daily_report():
    if not login_required():
        return redirect(url_for("login"))

    latest = get_latest_telemetry()
    security_summary = get_security_summary()
    security_logs = get_recent_security_logs(10)

    return render_template(
        "index.html",
        page="daily_report",
        data=latest,
        security_summary=security_summary,
        security_logs=security_logs
    )


@app.route("/export-csv")
def export_csv():
    if not login_required():
        return redirect(url_for("login"))

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["Secure Smart BioBin HMS Export"])
    writer.writerow([])
    writer.writerow(["Telemetry Data"])
    writer.writerow([
        "Timestamp",
        "Fill Level",
        "Temperature",
        "Humidity",
        "Moisture Value",
        "Moisture Status",
        "Lock Status",
        "Quarantine Status",
        "Action Required"
    ])

    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT timestamp, fill_level, temperature, humidity, moisture_value,
               moisture_status, lock_status, quarantine_status, action_required
        FROM telemetry
        ORDER BY id DESC
    """)

    for row in cursor.fetchall():
        writer.writerow([
            row["timestamp"],
            row["fill_level"],
            row["temperature"],
            row["humidity"],
            row["moisture_value"],
            row["moisture_status"],
            row["lock_status"],
            row["quarantine_status"],
            row["action_required"]
        ])

    writer.writerow([])
    writer.writerow(["RFID Security Logs"])
    writer.writerow([
        "Timestamp",
        "Card UID",
        "Action",
        "Status",
        "Source"
    ])

    cursor.execute("""
        SELECT timestamp, card_uid, action, status, source
        FROM security_logs
        ORDER BY id DESC
    """)

    for row in cursor.fetchall():
        writer.writerow([
            row["timestamp"],
            row["card_uid"],
            row["action"],
            row["status"],
            row["source"]
        ])

    conn.close()

    response = Response(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=securebiobin_report.csv"

    return response


@app.route("/pdf-report")
def pdf_report():
    if not login_required():
        return redirect(url_for("login"))

    latest = get_latest_telemetry()
    security_summary = get_security_summary()
    security_logs = get_recent_security_logs(10)

    return render_template(
        "index.html",
        page="pdf_report",
        data=latest,
        security_summary=security_summary,
        security_logs=security_logs
    )

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    message = None
    error = None

    if request.method == "POST":

        email = request.form.get("email")
        

        if email != USERNAME:
            
            error = "Email address not recognised."
        else:
            try:
                send_reset_email(email)
                message = (
                    f"Password reset request received for {email}. "
                    f"The administrator has been notified."
                )
            except Exception as e:
                print("Email sending failed:", e)
                error = (
                    "Password reset request could not be sent. "
                    "Please try again later."
                )

    return render_template(
        "index.html",
        page="forgot_password",
        message=message,
        error=error
    )

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

init_db()

mqtt_client = mqtt.Client()

mqtt_client.username_pw_set(
    MQTT_USERNAME,
    MQTT_PASSWORD
)

mqtt_client.tls_set()

mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

mqtt_client.connect(
    MQTT_BROKER,
    MQTT_PORT,
    60
)

mqtt_client.loop_start()



if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)