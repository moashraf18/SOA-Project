"""Doctor & Schedule Service (port 5002).
"""
from datetime import datetime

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


@app.errorhandler(500)
def handle_500(e):
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)



if config.USE_FAKE_DATA:
    import fake_data

    def db_get_doctors(specialty=None):
        doctors = fake_data.DOCTORS
        if specialty:
            doctors = [d for d in doctors if d["specialty"].lower() == specialty.lower()]
        return [dict(d) for d in doctors]

    def db_get_doctor(doctor_id):
        for d in fake_data.DOCTORS:
            if d["doctor_id"] == doctor_id:
                return dict(d)
        return None

    def db_get_available_slots(doctor_id, date=None):
        slots = [s for s in fake_data.SLOTS
                 if s["doctor_id"] == doctor_id and s["status"] == "AVAILABLE"
                 and (date is None or s["slot_date"] == date)]
        slots.sort(key=lambda s: (s["slot_date"], s["start_time"]))
        return [dict(s) for s in slots]

    def db_get_slot(slot_id):
        for s in fake_data.SLOTS:
            if s["slot_id"] == slot_id:
                return dict(s)
        return None
else:
   
    raise NotImplementedError("Write the MySQL data layer, or set USE_FAKE_DATA = True")



@app.get("/health")
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


@app.get("/api/doctors")
def list_doctors():
    specialty = request.args.get("specialty")
    return jsonify(db_get_doctors(specialty))


@app.get("/api/doctors/<int:doctor_id>")
def get_doctor(doctor_id):
    doctor = db_get_doctor(doctor_id)
    if doctor is None:
        return error_response("NOT_FOUND", f"Doctor {doctor_id} not found", 404)
    return jsonify(doctor)


@app.get("/api/doctors/<int:doctor_id>/slots")
def list_doctor_slots(doctor_id):
    if db_get_doctor(doctor_id) is None:
        return error_response("NOT_FOUND", f"Doctor {doctor_id} not found", 404)

    date = request.args.get("date")
    if date:
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return error_response("VALIDATION_ERROR", "date must be YYYY-MM-DD", 400)

    return jsonify(db_get_available_slots(doctor_id, date))


@app.get("/api/slots/<int:slot_id>")
def get_slot(slot_id):
    slot = db_get_slot(slot_id)
    if slot is None:
        return error_response("NOT_FOUND", f"Slot {slot_id} not found", 404)
    return jsonify(slot)



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=True)
