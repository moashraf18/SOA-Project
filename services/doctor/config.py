import os

try:
    from dotenv import load_dotenv
    load_dotenv()         
except ImportError:
    pass                  

T = 0                      
SERVICE_NAME = "doctor"
PORT = 5002

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "clinic_user"),
    "password": os.environ.get("DB_PASSWORD", "choose_a_password"),
    "database": os.environ.get("DB_NAME", "clinic_system"),
}