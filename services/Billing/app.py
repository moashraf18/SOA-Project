
from decimal import Decimal, ROUND_HALF_UP

import mysql.connector
import requests
from flask import Flask, jsonify, request

import config

app = Flask(__name__)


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


@app.errorhandler(mysql.connector.Error)
def handle_db_error(e):
    app.logger.error("Database error: %s", e)
    return error_response("INTERNAL_ERROR", "Database error", 500)


@app.errorhandler(500)
def handle_500(e):
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)



def get_conn():
    return mysql.connector.connect(**config.DB_CONFIG)


def fetch_one(sql, params=()):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchone()
    finally:
        conn.close()


def money(value):
    """Decimal rounded to 2 places (half up)."""
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def call_service(label, url, not_found_message):
    """GET another service. Down, timeout or server error -> 503; 404 -> 404."""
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


def plan_to_json(row):
    return {
        "plan_code": row["plan_code"],
        "plan_name": row["plan_name"],
        "coverage_percent": float(row["coverage_percent"]),
        "max_coverage": float(row["max_coverage"]),
    }


def invoice_to_json(row):
    return {
        "invoice_id": row["invoice_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "consultation_fee": float(row["consultation_fee"]),
        "loyalty_discount": float(row["loyalty_discount"]),
        "insurance_covered": float(row["insurance_covered"]),
        "booking_fee": float(row["booking_fee"]),
        "total": float(row["total"]),
        "status": row["status"],
        "created_at": row["created_at"].isoformat(sep=" ", timespec="seconds"),
    }


def calculate(patient_id, doctor_id):
   
    doctor = call_service("Doctor", f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
                          f"Doctor {doctor_id} not found")
    patient = call_service("Patient", f"{config.PATIENT_URL}/api/patients/{patient_id}",
                           f"Patient {patient_id} not found")

    fee = money(Decimal(str(doctor["consultation_fee"])))                      # 1
    visits = int(patient.get("completed_visits") or 0)
    if visits >= config.LOYALTY_THRESHOLD:                                      # 2
        loyalty = money(fee * Decimal(config.LOYALTY_PERCENT) / 100)
    else:
        loyalty = Decimal("0.00")
    after_discount = fee - loyalty                                              # 3

    plan_code = patient.get("insurance_plan_code")                              # 4
    covered = Decimal("0.00")
    if plan_code:
        plan = fetch_one("SELECT * FROM insurance_plans WHERE plan_code=%s", (plan_code,))
        if plan is not None:
            covered = money(after_discount * plan["coverage_percent"] / 100)
            covered = min(covered, money(plan["max_coverage"]))

    booking_fee = money(config.BOOKING_FEE)                                     # 5
    total = after_discount - covered + booking_fee                              # 6

    return {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": fee,
        "loyalty_discount": loyalty,
        "insurance_plan": plan_code,
        "insurance_covered": covered,
        "booking_fee": booking_fee,
        "total": money(total),
    }


def breakdown_to_json(b):
    return {k: (float(v) if isinstance(v, Decimal) else v) for k, v in b.items()}



@app.get("/health")
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


@app.get("/api/billing/plans/<plan_code>")
def get_plan(plan_code):
    row = fetch_one("SELECT * FROM insurance_plans WHERE plan_code=%s", (plan_code,))
    if row is None:
        return error_response("NOT_FOUND", f"Plan {plan_code} not found", 404)
    return jsonify(plan_to_json(row))


@app.post("/api/billing/quote")
def quote():
    body = request.get_json(silent=True)
    patient_id = need_int(body, "patient_id")
    doctor_id = need_int(body, "doctor_id")
    return jsonify(breakdown_to_json(calculate(patient_id, doctor_id)))        


@app.post("/api/billing/invoices")
def create_invoice():
    body = request.get_json(silent=True)
    appointment_id = need_int(body, "appointment_id")
    patient_id = need_int(body, "patient_id")
    doctor_id = need_int(body, "doctor_id")

    def already_invoiced():
        return error_response("INVOICE_EXISTS", f"Appointment {appointment_id} already has an invoice", 409)

    if fetch_one("SELECT invoice_id FROM invoices WHERE appointment_id=%s", (appointment_id,)):
        return already_invoiced()

    b = calculate(patient_id, doctor_id)

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(
                "INSERT INTO invoices (appointment_id, patient_id, consultation_fee, loyalty_discount,"
                " insurance_covered, booking_fee, total) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (appointment_id, patient_id, b["consultation_fee"], b["loyalty_discount"],
                 b["insurance_covered"], b["booking_fee"], b["total"]),
            )
        except mysql.connector.IntegrityError:     
            return already_invoiced()
        conn.commit()                               
        cur.execute("SELECT * FROM invoices WHERE invoice_id=%s", (cur.lastrowid,))
        row = cur.fetchone()
    finally:
        conn.close()
    return jsonify(invoice_to_json(row)), 201


@app.get("/api/billing/invoices/<int:appointment_id>")
def get_invoice(appointment_id):
    row = fetch_one("SELECT * FROM invoices WHERE appointment_id=%s", (appointment_id,))
    if row is None:
        return error_response("NOT_FOUND", f"No invoice for appointment {appointment_id}", 404)
    return jsonify(invoice_to_json(row))

@app.put("/api/billing/invoices/<int:appointment_id>/cancel")
def cancel_invoice(appointment_id):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)

        cur.execute(
            "SELECT * FROM invoices WHERE appointment_id=%s",
            (appointment_id,)
        )
        row = cur.fetchone()

        if row is None:
            return error_response(
                "NOT_FOUND",
                f"No invoice for appointment {appointment_id}", 404 )

        if row["status"] != "ISSUED":
            return error_response(
                "INVALID_STATUS",
                f"Invoice for appointment {appointment_id} cannot be cancelled", 409 )

        cur.execute(
            "UPDATE invoices SET status='CANCELLED' "
            "WHERE appointment_id=%s AND status='ISSUED'",
            (appointment_id,)  )

        if cur.rowcount == 0:
            conn.rollback()
            return error_response(
                "INVALID_STATUS",
                f"Invoice for appointment {appointment_id} cannot be cancelled", 409 )

        conn.commit()

        cur.execute(
            "SELECT * FROM invoices WHERE appointment_id=%s",
            (appointment_id,)
        )
        updated_row = cur.fetchone()

        return jsonify(invoice_to_json(updated_row)), 200

    finally:
        conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False)