TEAM_NUMBER = 9999 # We'll change it when we know our TN ISA
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
PORT = 5005

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": "clinic_pass_123",
    "database": "clinic_system",
}

APPOINTMENT_SERVICE_URL = "http://localhost:5001"
DOCTOR_SERVICE_URL = "http://localhost:5002"
BILLING_SERVICE_URL = "http://localhost:5003"
PATIENT_SERVICE_URL = "http://localhost:5004"