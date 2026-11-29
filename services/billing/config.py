TEAM_NUMBER = 9999 # We'll change it when we know our TN ISA

CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)
LOYALTY_DISCOUNT_PERCENT = 10

PORT = 5003

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": "clinic_pass_123",
    "database": "clinic_system",
}

DOCTOR_SERVICE_URL = "http://localhost:5002"
PATIENT_SERVICE_URL = "http://localhost:5004"