from datetime import datetime
import mysql.connector
from flask import Flask, jsonify, request
import requests
import config

app = Flask(__name__)


class ApiError(Exception):
    def __init__(self, code, message, status):
        self.code, self.message, self.status = code, message, status


@app.errorhandler(ApiError)
def handle_api_error(e):
    return error_response(e.code, e.message, e.status)


def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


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


def put_service(label, url):
    try:
        resp = requests.put(url, timeout=config.REQUEST_TIMEOUT)
    except requests.exceptions.RequestException:
        raise ApiError("SERVICE_UNAVAILABLE", f"{label} service is unavailable", 503)

    try:
        data = resp.json()
    except ValueError:
        raise ApiError("SERVICE_UNAVAILABLE", f"{label} service sent an invalid reply", 503)

    if resp.status_code == 200:
        return data

    if isinstance(data, dict) and "error" in data:
        error = data["error"]
        raise ApiError(
            error.get("code", "SERVICE_UNAVAILABLE"),
            error.get("message", f"{label} service returned an error"),
            resp.status_code
        )

    raise ApiError("SERVICE_UNAVAILABLE", f"{label} service returned an error", 503)


def post_service(label, url, payload):
    try:
        resp = requests.post(
            url,
            json=payload,
            timeout=config.REQUEST_TIMEOUT
        )
    except requests.exceptions.RequestException:
        raise ApiError("SERVICE_UNAVAILABLE", f"{label} service is unavailable", 503)

    try:
        data = resp.json()
    except ValueError:
        raise ApiError("SERVICE_UNAVAILABLE", f"{label} service sent an invalid reply", 503)

    if resp.status_code in (200, 201):
        return data

    if isinstance(data, dict) and "error" in data:
        error = data["error"]
        raise ApiError(
            error.get("code", "SERVICE_UNAVAILABLE"),
            error.get("message", f"{label} service returned an error"),
            resp.status_code
        )

    raise ApiError("SERVICE_UNAVAILABLE", f"{label} service returned an error", 503)


def need_int(body, field):
    value = body.get(field) if isinstance(body, dict) else None

    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ApiError("VALIDATION_ERROR", f"{field} is required and must be a positive integer", 400)

    return value


def appointment_to_json(row):
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"],
        "created_at": row["created_at"].isoformat(sep=" ", timespec="seconds"),
        "updated_at": row["updated_at"].isoformat(sep=" ", timespec="seconds"),
    }


@app.post("/api/appointments/book")
def book_appointment():
    body = request.get_json(silent=True)

    if not isinstance(body, dict):
        raise ApiError("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    patient_id = need_int(body, "patient_id")
    doctor_id = need_int(body, "doctor_id")
    slot_id = need_int(body, "slot_id")

    reason = body.get("reason", "")

    if reason is None:
        reason = ""

    if not isinstance(reason, str) or len(reason) > 255:
        raise ApiError("VALIDATION_ERROR", "reason must be a string with maximum 255 characters", 400)

    # Check if patient exists
    call_service(
        "Patient",
        f"{config.PATIENT_URL}/api/patients/{patient_id}",
        "Patient not found"
    )

    # Check if slot exists
    slot = call_service(
        "Doctor",
        f"{config.DOCTOR_URL}/api/slots/{slot_id}",
        "Slot not found"
    )

    # Check if slot belongs to the requested doctor
    if slot["doctor_id"] != doctor_id:
        raise ApiError(
            "VALIDATION_ERROR",
            "The selected slot does not belong to this doctor",
            400
        )

    # Get doctor details
    doctor = call_service(
        "Doctor",
        f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
        "Doctor not found"
    )

    # Reserve the slot
    put_service(
        "Doctor",
        f"{config.DOCTOR_URL}/api/slots/{slot_id}/reserve"
    )

    # Insert appointment into database (undo the reservation if this fails)
    try:
        db = get_db()
        cursor = db.cursor()

        cursor.execute(
            """
            INSERT INTO appointments
                (patient_id, doctor_id, slot_id, reason, status)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (patient_id, doctor_id, slot_id, reason, "CONFIRMED")
        )

        db.commit()
        appointment_id = cursor.lastrowid

        cursor.close()
        db.close()
    except mysql.connector.Error:
        try:
            put_service(
                "Doctor",
                f"{config.DOCTOR_URL}/api/slots/{slot_id}/release"
            )
        except ApiError:
            pass
        raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable. The slot was released.", 503)

    # Create invoice through Billing Service
    try:
        invoice = post_service(
            "Billing",
            f"{config.BILLING_URL}/api/billing/invoices",
            {
                "appointment_id": appointment_id,
                "patient_id": patient_id,
                "doctor_id": doctor_id
            }
        )

    except ApiError:
        # Release the reserved slot
        try:
            put_service(
                "Doctor",
                f"{config.DOCTOR_URL}/api/slots/{slot_id}/release"
            )
        except ApiError:
            pass

        # Cancel the appointment
        try:
            db = get_db()
            cursor = db.cursor()

            cursor.execute(
                "UPDATE appointments SET status = %s WHERE appointment_id = %s",
                ("CANCELLED", appointment_id)
            )

            db.commit()
            cursor.close()
            db.close()
        except mysql.connector.Error:
            pass

        raise ApiError(
            "SERVICE_UNAVAILABLE",
            "Billing service is unavailable. Appointment was cancelled.",
            503
        )

    # Send confirmation notification
    notification_status = "SENT"
    try:
        post_service(
            "Notification",
            f"{config.NOTIFICATION_URL}/api/notifications/send",
            {
                "appointment_id": appointment_id,
                "type": "CONFIRMED"
            }
        )
    except ApiError:
        notification_status = "FAILED"

    # Return booking details
    return jsonify({
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": {
            "doctor_id": doctor["doctor_id"],
            "name": doctor["name"],
            "room": doctor["room"]
        },
        "slot": {
            "slot_id": slot["slot_id"],
            "slot_date": slot["slot_date"],
            "start_time": slot["start_time"]
        },
        "invoice": {
            "total": invoice["total"],
            "insurance_covered": invoice["insurance_covered"],
            "booking_fee": invoice["booking_fee"]
        },
        "notification": notification_status
    }), 201


@app.get("/api/appointments/<int:appointment_id>")
def get_appointment(appointment_id):
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE appointment_id = %s",
            (appointment_id,)
        )
        row = cursor.fetchone()
    except mysql.connector.Error:
        raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()

    if row is None:
        raise ApiError("NOT_FOUND", f"Appointment {appointment_id} not found", 404)

    return jsonify(appointment_to_json(row))


@app.get("/api/appointments")
def list_appointments():
    doctor_id_raw = request.args.get("doctor_id")

    # ---- F1: doctor dashboard (doctor_id + date) ----
    if doctor_id_raw is not None:
        if not doctor_id_raw.isdigit() or int(doctor_id_raw) <= 0:
            raise ApiError("VALIDATION_ERROR", "doctor_id must be a positive integer", 400)
        doctor_id = int(doctor_id_raw)

        date_raw = request.args.get("date")
        if date_raw is None:
            raise ApiError("VALIDATION_ERROR", "date is required (YYYY-MM-DD)", 400)
        try:
            date_value = datetime.strptime(date_raw, "%Y-%m-%d").date().isoformat()
        except ValueError:
            raise ApiError("VALIDATION_ERROR", "date must be in YYYY-MM-DD format", 400)

        call_service(
            "Doctor",
            f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
            f"Doctor {doctor_id} not found"
        )

        conn = None
        try:
            conn = get_db()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
                "created_at, updated_at FROM appointments "
                "WHERE doctor_id = %s AND status <> 'CANCELLED' ORDER BY appointment_id",
                (doctor_id,)
            )
            rows = cursor.fetchall()
        except mysql.connector.Error:
            raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
        finally:
            if conn is not None and conn.is_connected():
                conn.close()

        patient_names = {}
        result = []
        for r in rows:
            try:
                slot = call_service(
                    "Doctor",
                    f"{config.DOCTOR_URL}/api/slots/{r['slot_id']}",
                    "Slot not found"
                )
            except ApiError as e:
                if e.status == 404:
                    continue
                raise

            if slot["slot_date"] != date_value:
                continue

            pid = int(r["patient_id"])
            if pid not in patient_names:
                try:
                    patient = call_service(
                        "Patient",
                        f"{config.PATIENT_URL}/api/patients/{pid}",
                        "Patient not found"
                    )
                    patient_names[pid] = patient["name"]
                except ApiError as e:
                    if e.status == 404:
                        patient_names[pid] = None
                    else:
                        raise

            item = appointment_to_json(r)
            item["patient_name"] = patient_names[pid]
            item["slot_date"] = slot["slot_date"]
            item["start_time"] = slot["start_time"]
            result.append(item)

        result.sort(key=lambda x: x["start_time"])
        return jsonify(result)

    # ---- patient history (patient_id) ----
    patient_id_raw = request.args.get("patient_id")

    if patient_id_raw is None or not patient_id_raw.isdigit() or int(patient_id_raw) <= 0:
        raise ApiError("VALIDATION_ERROR", "patient_id is required and must be a positive integer", 400)

    patient_id = int(patient_id_raw)

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE patient_id = %s "
            "ORDER BY created_at DESC, appointment_id DESC",
            (patient_id,)
        )
        rows = cursor.fetchall()
    except mysql.connector.Error:
        raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()

    return jsonify([appointment_to_json(r) for r in rows])


def load_appointment(appointment_id):
    """Returns the appointment row (dict) or raises 404 / 503."""
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE appointment_id = %s",
            (appointment_id,)
        )
        row = cursor.fetchone()
    except mysql.connector.Error:
        raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()

    if row is None:
        raise ApiError("NOT_FOUND", "Appointment not found", 404)
    return row


def change_status(appointment_id, new_status, expected_status):
    """
    Changes the status only if it is still expected_status (one atomic UPDATE).
    Returns True when a row changed. Raises 503 if the database is down.
    """
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s",
            (new_status, appointment_id, expected_status)
        )
        conn.commit()
        return cursor.rowcount == 1
    except mysql.connector.Error:
        raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()


def try_change_status(appointment_id, new_status, expected_status):
    """Compensation helper: never raises."""
    try:
        change_status(appointment_id, new_status, expected_status)
    except ApiError:
        pass


def try_put(label, url):
    """Compensation helper: never raises."""
    try:
        put_service(label, url)
    except ApiError:
        pass


def send_notification(appointment_id, notif_type):
    """Returns "SENT" or "FAILED". A notification problem never fails the main action."""
    try:
        post_service(
            "Notification",
            f"{config.NOTIFICATION_URL}/api/notifications/send",
            {"appointment_id": appointment_id, "type": notif_type}
        )
        return "SENT"
    except ApiError:
        return "FAILED"


def unavailable(label, what_happened):
    return ApiError("SERVICE_UNAVAILABLE", f"{label} service is unavailable. {what_happened}", 503)


@app.put("/api/appointments/<int:appointment_id>/cancel")
def cancel_appointment(appointment_id):
    # 1. Load the appointment (404) and check the status (409)
    appointment = load_appointment(appointment_id)
    if appointment["status"] != "CONFIRMED":
        raise ApiError("INVALID_STATUS", "Appointment is not CONFIRMED", 409)

    slot_id = appointment["slot_id"]
    slot_url = f"{config.DOCTOR_URL}/api/slots/{slot_id}"

    # 2. Set the status to CANCELLED (atomic: only if it is still CONFIRMED)
    if not change_status(appointment_id, "CANCELLED", "CONFIRMED"):
        raise ApiError("INVALID_STATUS", "Appointment is not CONFIRMED", 409)

    # 3. Release the slot. If Doctor & Schedule is down, undo step 2.
    try:
        put_service("Doctor", f"{slot_url}/release")
    except ApiError as e:
        if e.status >= 500:
            try_change_status(appointment_id, "CONFIRMED", "CANCELLED")
            raise unavailable("Doctor & Schedule", "The appointment was not cancelled.")
        # 404 / 409: the slot is already free, nothing more to do

    # 4. Cancel the invoice. If Billing is down, undo steps 3 and 2.
    try:
        put_service("Billing", f"{config.BILLING_URL}/api/billing/invoices/{appointment_id}/cancel")
    except ApiError as e:
        if e.status >= 500:
            try_put("Doctor", f"{slot_url}/reserve")
            try_change_status(appointment_id, "CONFIRMED", "CANCELLED")
            raise unavailable("Billing", "The appointment was not cancelled.")
        # 404 / 409: no invoice, or it is already cancelled

    # 5. Notify (the cancellation succeeds even if this fails)
    notification = send_notification(appointment_id, "CANCELLED")

    # 6. Return the updated appointment
    result = appointment_to_json(load_appointment(appointment_id))
    result["notification"] = notification
    return jsonify(result), 200


@app.put("/api/appointments/<int:appointment_id>/complete")
def complete_appointment(appointment_id):
    # 1. Load the appointment (404) and check the status (409)
    appointment = load_appointment(appointment_id)
    if appointment["status"] != "CONFIRMED":
        raise ApiError("INVALID_STATUS", "Appointment is not CONFIRMED", 409)

    # 2. Set the status to COMPLETED (atomic: only if it is still CONFIRMED)
    if not change_status(appointment_id, "COMPLETED", "CONFIRMED"):
        raise ApiError("INVALID_STATUS", "Appointment is not CONFIRMED", 409)

    # 3. Add one completed visit for the patient (loyalty). If this fails, undo step 2
    #    so the visit is not lost and the doctor can press the button again.
    try:
        put_service("Patient", f"{config.PATIENT_URL}/api/patients/{appointment['patient_id']}/visits")
    except ApiError as e:
        try_change_status(appointment_id, "CONFIRMED", "COMPLETED")
        if e.status >= 500:
            raise unavailable("Patient", "The visit was not completed.")
        raise

    # 4. Notify (the visit is completed even if this fails)
    notification = send_notification(appointment_id, "COMPLETED")

    result = appointment_to_json(load_appointment(appointment_id))
    result["notification"] = notification
    return jsonify(result), 200


@app.put("/api/appointments/<int:appointment_id>/reschedule")
def reschedule_appointment(appointment_id):
    """F2 (bonus): move a CONFIRMED appointment to another slot of the same doctor."""
    data = request.get_json(silent=True)
    new_slot_id = data.get("new_slot_id") if isinstance(data, dict) else None

    if isinstance(new_slot_id, bool) or not isinstance(new_slot_id, int) or new_slot_id <= 0:
        raise ApiError("VALIDATION_ERROR", "new_slot_id is required and must be a positive integer", 400)

    # 1. Load the appointment (404) and check the status (409)
    appointment = load_appointment(appointment_id)
    if appointment["status"] != "CONFIRMED":
        raise ApiError("INVALID_STATUS", "Appointment is not CONFIRMED", 409)

    old_slot_id = appointment["slot_id"]
    doctor_id = appointment["doctor_id"]

    if new_slot_id == old_slot_id:
        raise ApiError("VALIDATION_ERROR", "Choose a different slot", 400)

    # 2. The new slot must exist and belong to the same doctor
    new_slot = call_service("Doctor", f"{config.DOCTOR_URL}/api/slots/{new_slot_id}", "Slot not found")
    if new_slot["doctor_id"] != doctor_id:
        raise ApiError("VALIDATION_ERROR", "New slot must belong to the same doctor", 400)

    # 3. Reserve the new slot first (409 SLOT_NOT_AVAILABLE if somebody took it)
    put_service("Doctor", f"{config.DOCTOR_URL}/api/slots/{new_slot_id}/reserve")

    # 4. Release the old slot (undo step 3 if that fails)
    try:
        put_service("Doctor", f"{config.DOCTOR_URL}/api/slots/{old_slot_id}/release")
    except ApiError as e:
        if e.status >= 500:
            try_put("Doctor", f"{config.DOCTOR_URL}/api/slots/{new_slot_id}/release")
            raise unavailable("Doctor & Schedule", "The appointment was not changed.")
        # 404 / 409: the old slot is already free, carry on

    # 5. Point the appointment at the new slot (undo steps 3 and 4 if this fails)
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE appointments SET slot_id = %s WHERE appointment_id = %s AND status = 'CONFIRMED'",
            (new_slot_id, appointment_id)
        )
        conn.commit()
        changed = cursor.rowcount == 1
    except mysql.connector.Error:
        try_put("Doctor", f"{config.DOCTOR_URL}/api/slots/{old_slot_id}/reserve")
        try_put("Doctor", f"{config.DOCTOR_URL}/api/slots/{new_slot_id}/release")
        raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable. The appointment was not changed.", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()

    if not changed:
        try_put("Doctor", f"{config.DOCTOR_URL}/api/slots/{old_slot_id}/reserve")
        try_put("Doctor", f"{config.DOCTOR_URL}/api/slots/{new_slot_id}/release")
        raise ApiError("INVALID_STATUS", "Appointment is not CONFIRMED", 409)

    # 6. Notify. The invoice does not change: same doctor, same fee.
    notification = send_notification(appointment_id, "RESCHEDULED")

    result = appointment_to_json(load_appointment(appointment_id))
    result["old_slot_id"] = old_slot_id
    result["new_slot_id"] = new_slot_id
    result["notification"] = notification
    return jsonify(result), 200


@app.get("/health")
def health():
    return jsonify({
        "service": config.SERVICE_NAME,
        "status": "UP"
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False)