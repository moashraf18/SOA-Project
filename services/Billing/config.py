import os

T = 9
SERVICE_NAME = "billing"
PORT = 5003
                                 
CLINIC_NAME = f"MediBook-{T}"
BOOKING_FEE = 20 + T                   
LOYALTY_THRESHOLD = 3 + (T % 3)        
LOYALTY_PERCENT = 10                    

DOCTOR_URL = os.environ.get("DOCTOR_URL", "http://localhost:5002")
PATIENT_URL = os.environ.get("PATIENT_URL", "http://localhost:5004")
REQUEST_TIMEOUT = 3

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "clinic_user"),
    "password": os.environ.get("DB_PASSWORD", "choose_a_password"),
    "database": os.environ.get("DB_NAME", "clinic_system"),
}