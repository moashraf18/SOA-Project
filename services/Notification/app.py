import mysql.connector
import requests
from flask import Flask, jsonify, request

import config

app = Flask(__name__)

VALID_TYPES = ("CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED")


class ApiError(Exception):
    def __init__(self, code, message, status):
        self.code, self.message, self.status = code, message, status


def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(ApiError)
def handle_api_error(e):
    return error_response(e.code, e.message, e.status)


@app.errorhandler(404)
def handle_404(e):
    return error_response("NOT_FOUND", "Resource not found", 404)


@app.errorhandler(405)
def handle_405(e):
    return error_response("VALIDATION_ERROR", "Method not allowed", 405)


@app.errorhandler(500)
def handle_500(e):
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


def get_db():
    return mysql.connector.connect(**config.DB_CONFIG)


def call_service(label, url, not_found_message):
    try:
        resp = requests.get(url, timeout=config.REQUEST_TIMEOUT)
    except requests.exceptions.RequestException:
        raise ApiError("SERVICE_UNAVAILABLE", f"{label} service is unavailable", 503)

    if resp.status_code == 404:
        raise ApiError("NOT_FOUND", not_found_message, 404)

    if resp.status_code != 200:
        raise ApiError("SERVICE_UNAVAILABLE", f"{label} service returned an error", 503)

    try:
        return resp.json()
    except ValueError:
        raise ApiError("SERVICE_UNAVAILABLE", f"{label} service sent an invalid reply", 503)


def need_int(body, field):
    value = body.get(field) if isinstance(body, dict) else None
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ApiError("VALIDATION_ERROR", f"{field} is required and must be a positive integer", 400)
    return value


def build_messages(notif_type, appt_id, patient, doctor, slot, total):
    first_name = patient["name"].split()[0]
    clinic = config.CLINIC_NAME
    date = slot["slot_date"]
    time = slot["start_time"]

    if notif_type == "CONFIRMED":
        subject = f"[{clinic}] Appointment #{appt_id} confirmed"
        body = (f"Dear {first_name}, your appointment with {doctor['name']} is on "
                f"{date} at {time}, room {doctor['room']}. Amount due: {total:.2f} EGP.")
        sms = f"{clinic}: Appt #{appt_id} confirmed {date} {time}. Pay {total:.2f} EGP."
    elif notif_type == "CANCELLED":
        subject = f"[{clinic}] Appointment #{appt_id} cancelled"
        body = (f"Dear {first_name}, your appointment with {doctor['name']} on "
                f"{date} at {time} has been cancelled.")
        sms = f"{clinic}: Appt #{appt_id} cancelled ({date} {time})."
    elif notif_type == "COMPLETED":
        subject = f"[{clinic}] Appointment #{appt_id} completed"
        body = (f"Dear {first_name}, your visit with {doctor['name']} on "
                f"{date} at {time} is completed. Thank you for choosing {clinic}.")
        sms = f"{clinic}: Appt #{appt_id} completed. Thank you!"
    else:  # RESCHEDULED
        subject = f"[{clinic}] Appointment #{appt_id} rescheduled"
        body = (f"Dear {first_name}, your appointment with {doctor['name']} has been "
                f"moved to {date} at {time}, room {doctor['room']}.")
        sms = f"{clinic}: Appt #{appt_id} rescheduled to {date} {time}."

    email_text = f"EMAIL TO: {patient['email']}\nSubject: {subject}\nBody: {body}"
    sms_text = f"SMS TO: {patient['phone']} | {sms}"
    return email_text, sms_text


@app.get("/health")
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


@app.post("/api/notifications/send")
def send_notification():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    appointment_id = need_int(body, "appointment_id")
    notif_type = body.get("type")
    if notif_type not in VALID_TYPES:
        raise ApiError("VALIDATION_ERROR",
                       "type must be one of CONFIRMED, CANCELLED, COMPLETED, RESCHEDULED", 400)

    appointment = call_service(
        "Appointment",
        f"{config.APPOINTMENT_URL}/api/appointments/{appointment_id}",
        f"Appointment {appointment_id} not found")

    patient_id = appointment["patient_id"]
    patient = call_service(
        "Patient",
        f"{config.PATIENT_URL}/api/patients/{patient_id}",
        f"Patient {patient_id} not found")
    doctor = call_service(
        "Doctor",
        f"{config.DOCTOR_URL}/api/doctors/{appointment['doctor_id']}",
        "Doctor not found")
    slot = call_service(
        "Doctor",
        f"{config.DOCTOR_URL}/api/slots/{appointment['slot_id']}",
        "Slot not found")

    total = 0.0
    if notif_type == "CONFIRMED":
        invoice = call_service(
            "Billing",
            f"{config.BILLING_URL}/api/billing/invoices/{appointment_id}",
            f"No invoice for appointment {appointment_id}")
        total = float(invoice["total"])

    email_text, sms_text = build_messages(
        notif_type, appointment_id, patient, doctor, slot, total)

    print(email_text, flush=True)
    print(sms_text, flush=True)
    print("-" * 60, flush=True)

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO notification_log (appointment_id, patient_id, channel, type, message) "
            "VALUES (%s, %s, %s, %s, %s)",
            (appointment_id, patient_id, "EMAIL", notif_type, email_text))
        cursor.execute(
            "INSERT INTO notification_log (appointment_id, patient_id, channel, type, message) "
            "VALUES (%s, %s, %s, %s, %s)",
            (appointment_id, patient_id, "SMS", notif_type, sms_text))
        conn.commit()
    except mysql.connector.Error:
        raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()

    return jsonify({"logged": 2}), 201


@app.get("/api/notifications")
def list_notifications():
    patient_id_raw = request.args.get("patient_id")
    if patient_id_raw is None or not patient_id_raw.isdigit() or int(patient_id_raw) <= 0:
        raise ApiError("VALIDATION_ERROR", "patient_id is required and must be a positive integer", 400)
    patient_id = int(patient_id_raw)

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT notification_id, appointment_id, patient_id, channel, type, message, sent_at "
            "FROM notification_log WHERE patient_id = %s "
            "ORDER BY sent_at DESC, notification_id DESC",
            (patient_id,))
        rows = cursor.fetchall()
    except mysql.connector.Error:
        raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()

    for row in rows:
        row["sent_at"] = row["sent_at"].isoformat(sep=" ", timespec="seconds")
    return jsonify(rows)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False)