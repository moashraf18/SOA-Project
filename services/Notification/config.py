import os

T = 9
CLINIC_NAME = f"MediBook-{T}"
SERVICE_NAME = "notification"
PORT = 5005

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "clinic_user"),
    "password": os.environ.get("DB_PASSWORD", "choose_a_password"),
    "database": os.environ.get("DB_NAME", "clinic_system"),
}

APPOINTMENT_URL = os.environ.get("APPOINTMENT_URL", "http://127.0.0.1:5001")
DOCTOR_URL = os.environ.get("DOCTOR_URL", "http://127.0.0.1:5002")
BILLING_URL = os.environ.get("BILLING_URL", "http://127.0.0.1:5003")
PATIENT_URL = os.environ.get("PATIENT_URL", "http://127.0.0.1:5004")

REQUEST_TIMEOUT = 3