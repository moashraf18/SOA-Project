"""Doctor & Schedule Service (port 5002). Calls no other service.

Endpoints: /health, GET doctors, GET doctor, GET doctor slots, GET slot,
PUT slot reserve, PUT slot release.
"""
from datetime import datetime

import mysql.connector
from flask import Flask, jsonify, request

import config

app = Flask(__name__)



def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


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


def doctor_to_json(row):
    return {
        "doctor_id": row["doctor_id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "consultation_fee": float(row["consultation_fee"]),   # Decimal -> float
        "room": row["room"],
    }


def slot_to_json(row):
    return {
        "slot_id": row["slot_id"],
        "doctor_id": row["doctor_id"],
        "slot_date": row["slot_date"].isoformat(),                        
        "start_time": (datetime.min + row["start_time"]).strftime("%H:%M"),  
        "status": row["status"],
    }


def fetch_all(sql, params=()):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()


def fetch_one(sql, params=()):
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def change_slot_status(slot_id, new_status, required_status):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "UPDATE slots SET status=%s WHERE slot_id=%s AND status=%s",
            (new_status, slot_id, required_status),
        )
        changed = cur.rowcount
        conn.commit()                       

        cur.execute("SELECT * FROM slots WHERE slot_id=%s", (slot_id,))
        slot = cur.fetchone()
        if changed == 1:
            return "ok", slot
        return ("missing", None) if slot is None else ("wrong_status", None)
    finally:
        conn.close()



@app.get("/health")
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


@app.get("/api/doctors")
def list_doctors():
    specialty = request.args.get("specialty")
    if specialty:
        rows = fetch_all("SELECT * FROM doctors WHERE specialty=%s ORDER BY doctor_id", (specialty,))
    else:
        rows = fetch_all("SELECT * FROM doctors ORDER BY doctor_id")
    return jsonify([doctor_to_json(r) for r in rows])


@app.get("/api/doctors/<int:doctor_id>")
def get_doctor(doctor_id):
    row = fetch_one("SELECT * FROM doctors WHERE doctor_id=%s", (doctor_id,))
    if row is None:
        return error_response("NOT_FOUND", f"Doctor {doctor_id} not found", 404)
    return jsonify(doctor_to_json(row))


@app.get("/api/doctors/<int:doctor_id>/slots")
def list_doctor_slots(doctor_id):
    if fetch_one("SELECT doctor_id FROM doctors WHERE doctor_id=%s", (doctor_id,)) is None:
        return error_response("NOT_FOUND", f"Doctor {doctor_id} not found", 404)

    date = request.args.get("date")
    sql = "SELECT * FROM slots WHERE doctor_id=%s AND status='AVAILABLE'"
    params = [doctor_id]
    if date:
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return error_response("VALIDATION_ERROR", "date must be YYYY-MM-DD", 400)
        sql += " AND slot_date=%s"
        params.append(date)
    sql += " ORDER BY slot_date, start_time"

    return jsonify([slot_to_json(r) for r in fetch_all(sql, tuple(params))])


@app.get("/api/slots/<int:slot_id>")
def get_slot(slot_id):
    row = fetch_one("SELECT * FROM slots WHERE slot_id=%s", (slot_id,))
    if row is None:
        return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
    return jsonify(slot_to_json(row))


@app.put("/api/slots/<int:slot_id>/reserve")
def reserve_slot(slot_id):
    result, slot = change_slot_status(slot_id, "BOOKED", "AVAILABLE")
    if result == "missing":
        return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
    if result == "wrong_status":
        return error_response("SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked", 409)
    return jsonify(slot_to_json(slot))


@app.put("/api/slots/<int:slot_id>/release")
def release_slot(slot_id):
    result, slot = change_slot_status(slot_id, "AVAILABLE", "BOOKED")
    if result == "missing":
        return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
    if result == "wrong_status":
        return error_response("INVALID_STATUS", f"Slot {slot_id} is not booked", 409)
    return jsonify(slot_to_json(slot))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=True)
