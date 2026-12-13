TEAM_NUMBER = 14

CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)
LOYALTY_DISCOUNT_PERCENT = 10

PORT = 5003

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "clinic_user",
    "password": "clinic_pass_123",
    "database": "clinic_system",
}

DOCTOR_SERVICE_URL ="http://127.0.0.1:5002"
PATIENT_SERVICE_URL = "http://127.0.0.1:5004"