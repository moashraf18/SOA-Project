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


# ---------------- Phase 3: cancel, complete, reschedule ----------------

def load_appointment(appointment_id):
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

    return row


def update_row(sql, params):
    """Run one UPDATE and return the number of rows changed."""
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.rowcount
    except mysql.connector.Error:
        raise ApiError("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()


def require_confirmed(row):
    if row["status"] != "CONFIRMED":
        raise ApiError(
            "INVALID_STATUS",
            f"Appointment {row['appointment_id']} is {row['status']}, not CONFIRMED",
            409
        )


def change_status(appointment_id, old_status, new_status):
    # The WHERE clause makes sure only one of two simultaneous requests wins
    changed = update_row(
        "UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s",
        (new_status, appointment_id, old_status)
    )
    if changed == 0:
        raise ApiError("INVALID_STATUS", f"Appointment {appointment_id} is not {old_status}", 409)


def put_step(label, url, already_done=()):
    """PUT to another service. Error codes in already_done count as success.
    Any other failure becomes 503."""
    try:
        put_service(label, url)
    except ApiError as e:
        if e.code not in already_done:
            raise ApiError("SERVICE_UNAVAILABLE", f"{label} service is unavailable", 503)


def undo(action, *args):
    """Best-effort compensation: never hide the original error."""
    try:
        action(*args)
    except ApiError as e:
        app.logger.error("Compensation failed: %s", e.message)


def slot_url(slot_id, action):
    return f"{config.DOCTOR_URL}/api/slots/{slot_id}/{action}"


def notify(appointment_id, notif_type):
    # A failed notification must not fail the operation
    try:
        post_service(
            "Notification",
            f"{config.NOTIFICATION_URL}/api/notifications/send",
            {"appointment_id": appointment_id, "type": notif_type}
        )
        return "SENT"
    except ApiError as e:
        app.logger.warning("%s notification failed: %s", notif_type, e.message)
        return "FAILED"


@app.put("/api/appointments/<int:appointment_id>/cancel")
def cancel_appointment(appointment_id):
    row = load_appointment(appointment_id)
    require_confirmed(row)
    change_status(appointment_id, "CONFIRMED", "CANCELLED")
    slot_id = row["slot_id"]

    # Release the slot (INVALID_STATUS = it is already available)
    try:
        put_step("Doctor", slot_url(slot_id, "release"), ("INVALID_STATUS",))
    except ApiError:
        undo(change_status, appointment_id, "CANCELLED", "CONFIRMED")
        raise

    # Cancel the invoice (INVALID_STATUS = already cancelled, NOT_FOUND = no invoice)
    try:
        put_step(
            "Billing",
            f"{config.BILLING_URL}/api/billing/invoices/{appointment_id}/cancel",
            ("INVALID_STATUS", "NOT_FOUND")
        )
    except ApiError:
        undo(put_step, "Doctor", slot_url(slot_id, "reserve"))
        undo(change_status, appointment_id, "CANCELLED", "CONFIRMED")
        raise

    result = appointment_to_json(load_appointment(appointment_id))
    result["notification"] = notify(appointment_id, "CANCELLED")
    return jsonify(result)


@app.put("/api/appointments/<int:appointment_id>/complete")
def complete_appointment(appointment_id):
    row = load_appointment(appointment_id)
    require_confirmed(row)
    change_status(appointment_id, "CONFIRMED", "COMPLETED")

    try:
        put_step("Patient", f"{config.PATIENT_URL}/api/patients/{row['patient_id']}/visits")
    except ApiError:
        undo(change_status, appointment_id, "COMPLETED", "CONFIRMED")
        raise

    result = appointment_to_json(load_appointment(appointment_id))
    result["notification"] = notify(appointment_id, "COMPLETED")
    return jsonify(result)


@app.put("/api/appointments/<int:appointment_id>/reschedule")
def reschedule_appointment(appointment_id):
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError("VALIDATION_ERROR", "Request body must be a JSON object", 400)
    new_slot_id = need_int(body, "new_slot_id")

    row = load_appointment(appointment_id)
    require_confirmed(row)
    old_slot_id = row["slot_id"]

    new_slot = call_service(
        "Doctor", f"{config.DOCTOR_URL}/api/slots/{new_slot_id}", "Slot not found"
    )
    if new_slot["doctor_id"] != row["doctor_id"]:
        raise ApiError("VALIDATION_ERROR", "The new slot must belong to the same doctor", 400)

    # 1. Reserve the new slot first (409 if it is taken)
    try:
        put_service("Doctor", slot_url(new_slot_id, "reserve"))
    except ApiError as e:
        if e.status >= 500:
            raise ApiError("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)
        raise

    # 2. Release the old slot
    try:
        put_step("Doctor", slot_url(old_slot_id, "release"), ("INVALID_STATUS",))
    except ApiError:
        undo(put_step, "Doctor", slot_url(new_slot_id, "release"))
        raise

    # 3. Move the appointment (only if nobody changed it in the meantime)
    try:
        changed = update_row(
            "UPDATE appointments SET slot_id = %s "
            "WHERE appointment_id = %s AND slot_id = %s AND status = 'CONFIRMED'",
            (new_slot_id, appointment_id, old_slot_id)
        )
    except ApiError:
        undo(put_step, "Doctor", slot_url(old_slot_id, "reserve"))
        undo(put_step, "Doctor", slot_url(new_slot_id, "release"))
        raise

    if changed == 0:
        undo(put_step, "Doctor", slot_url(new_slot_id, "release"))
        raise ApiError("INVALID_STATUS", "The appointment was changed by another request", 409)

    result = appointment_to_json(load_appointment(appointment_id))
    result["notification"] = notify(appointment_id, "RESCHEDULED")
    return jsonify(result)


@app.get("/health")
def health():
    return jsonify({
        "service": config.SERVICE_NAME,
        "status": "UP"
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False)