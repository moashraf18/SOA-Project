import re

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.security import generate_password_hash , check_password_hash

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


@app.errorhandler(500)
def handle_500(e):
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


def get_db():
    return mysql.connector.connect(**config.DB_CONFIG)


@app.get("/health")
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


@app.post("/api/patients/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be JSON", 400)

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    password = data.get("password")
    plan_code = data.get("insurance_plan_code")

    # ---- validation ----
    if not isinstance(name, str) or not name.strip():
        return error_response("VALIDATION_ERROR", "Name must not be empty", 400)
    if not isinstance(email, str) or "@" not in email:
        return error_response("VALIDATION_ERROR", "Email must contain @", 400)
    if not isinstance(phone, str) or not re.fullmatch(r"01[0-9]{9}", phone):
        return error_response(
            "VALIDATION_ERROR", "Phone must be 11 digits starting with 01", 400)
    if not isinstance(password, str) or len(password) < 6:
        return error_response(
            "VALIDATION_ERROR", "Password must be at least 6 characters", 400)

    name = name.strip()
    email = email.strip().lower()

    if plan_code is not None and not isinstance(plan_code, str):
        return error_response(
            "VALIDATION_ERROR", "insurance_plan_code must be a string", 400)
    if isinstance(plan_code, str):
        plan_code = plan_code.strip() or None

    # ---- check the plan with the Billing service ----
    if plan_code:
        try:
            resp = requests.get(
                f"{config.BILLING_URL}/api/billing/plans/{plan_code}",
                timeout=config.REQUEST_TIMEOUT,
            )
        except requests.exceptions.RequestException:
            return error_response(
                "SERVICE_UNAVAILABLE", "Billing service is unavailable", 503)
        if resp.status_code == 404:
            return error_response(
                "VALIDATION_ERROR", f"Insurance plan {plan_code} not found", 400)
        if resp.status_code != 200:
            return error_response(
                "SERVICE_UNAVAILABLE", "Billing service returned an error", 503)

    # ---- save ----
    password_hash = generate_password_hash(password)
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code) "
            "VALUES (%s, %s, %s, %s, %s)",
            (name, email, phone, password_hash, plan_code),
        )
        conn.commit()
        patient_id = cursor.lastrowid
    except mysql.connector.IntegrityError as e:
        if e.errno == 1062:  # duplicate entry on the UNIQUE email
            return error_response("EMAIL_EXISTS", "Email is already registered", 409)
        return error_response("INTERNAL_ERROR", "Could not save the patient", 500)
    except mysql.connector.Error as e:
        print("DB ERROR:", e)
        return error_response("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()

    return jsonify({
        "patient_id": patient_id,
        "name": name,
        "email": email,
        "phone": phone,
        "insurance_plan_code": plan_code,
        "completed_visits": 0,
    }), 201

@app.post("/api/patients/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "JSON body is required", 400)

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not email.strip() \
            or not isinstance(password, str) or not password:
        return error_response("VALIDATION_ERROR", "Email and password are required", 400)

    email = email.strip().lower()  

    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT patient_id, name, password_hash FROM patients WHERE email = %s",
            (email,)
        )
        patient = cursor.fetchone()

        if not patient or not check_password_hash(patient["password_hash"], password):
            return error_response("INVALID_CREDENTIALS", "Invalid email or password", 401)

        return jsonify({
            "patient_id": patient["patient_id"],
            "name": patient["name"]
        }), 200

    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Database is unavailable", 503)

    finally:
        if conn is not None and conn.is_connected():
            conn.close()


@app.get("/api/patients/<int:patient_id>")
def get_patient(patient_id):
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,)
        )
        patient = cursor.fetchone()

        if not patient:
            return error_response("NOT_FOUND", "Patient not found", 404)

        return jsonify(patient), 200

    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Database is unavailable", 503)

    finally:
        if conn is not None and conn.is_connected():
            conn.close()


@app.put("/api/patients/<int:patient_id>/visits")
def update_patient_visits(patient_id):
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            UPDATE patients
            SET completed_visits = completed_visits + 1
            WHERE patient_id = %s
            """,
            (patient_id,)
        )

        if cursor.rowcount == 0:
            return error_response("NOT_FOUND", "Patient not found", 404)

        conn.commit()

        cursor.execute(
            "SELECT completed_visits FROM patients WHERE patient_id = %s",
            (patient_id,)
        )
        row = cursor.fetchone()
        return jsonify({
            "patient_id": patient_id,
            "completed_visits": row["completed_visits"]
        }), 200

    except mysql.connector.Error:
        if conn is not None:
            conn.rollback()
        return error_response("SERVICE_UNAVAILABLE", "Database is unavailable", 503)

    finally:
        if conn is not None and conn.is_connected():
            conn.close()
            
            
@app.get("/api/patients/<int:patient_id>/appointments")
def get_patient_appointments(patient_id):
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,)
        )
        patient = cursor.fetchone()
    except mysql.connector.Error:
        return error_response("SERVICE_UNAVAILABLE", "Database is unavailable", 503)
    finally:
        if conn is not None and conn.is_connected():
            conn.close()

    if patient is None:
        return error_response("NOT_FOUND", "Patient not found", 404)

    try:
        resp = requests.get(
            f"{config.APPOINTMENT_URL}/api/appointments",
            params={"patient_id": patient_id},
            timeout=config.REQUEST_TIMEOUT,
        )
    except requests.exceptions.RequestException:
        return error_response("SERVICE_UNAVAILABLE", "Appointment service is unavailable", 503)

    if resp.status_code != 200:
        return error_response("SERVICE_UNAVAILABLE", "Appointment service returned an error", 503)

    try:
        appointments = resp.json()
    except ValueError:
        return error_response("SERVICE_UNAVAILABLE", "Appointment service sent an invalid reply", 503)
    
    return jsonify({"patient": patient, "appointments": appointments}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False)