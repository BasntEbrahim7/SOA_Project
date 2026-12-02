import re
import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from config import APPOINTMENT_SERVICE_URL, BILLING_SERVICE_URL, DB_CONFIG, PORT

app = Flask(__name__)

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status

@app.errorhandler(404)
def handle_404(_e):
    return error_response("NOT_FOUND", "The requested resource was not found", 404)

@app.errorhandler(405)
def handle_405(_e):
    return error_response("METHOD_NOT_ALLOWED", "This method is not allowed here", 405)

@app.errorhandler(500)
def handle_500(_e):
    return error_response("INTERNAL_ERROR", "An unexpected server error occurred", 500)

def patient_to_json(row):
    return {
        "patient_id": row["patient_id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "insurance_plan_code": row["insurance_plan_code"],
        "completed_visits": row["completed_visits"],
    }

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "patient", "status": "UP"}), 200

def check_plan_exists(plan_code):
    try:
        response = requests.get(
            f"{BILLING_SERVICE_URL}/api/billing/plans/{requests.utils.quote(plan_code, safe='')}",
            timeout=3,
        )
    except requests.exceptions.RequestException:
        return error_response(
            "SERVICE_UNAVAILABLE", "Billing service is not available right now", 503
        )

    if response.status_code == 404:
        return error_response(
            "VALIDATION_ERROR", f"Insurance plan '{plan_code}' does not exist", 400
        )
    if response.status_code != 200:
        return error_response(
            "SERVICE_UNAVAILABLE", "Billing service gave an unexpected answer", 503
        )
    return None

@app.route("/api/patients/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip()
    phone = str(data.get("phone") or "").strip()
    password = str(data.get("password") or "")
    plan_code = str(data.get("insurance_plan_code") or "").strip() or None

    # 1) validation
    if not name:
        return error_response("VALIDATION_ERROR", "Name must not be empty", 400)
    if "@" not in email:
        return error_response("VALIDATION_ERROR", "Email must contain @", 400)
    if not re.fullmatch(r"01\d{9}", phone):
        return error_response(
            "VALIDATION_ERROR", "Phone must be 11 digits and start with 01", 400
        )
    if len(password) < 6:
        return error_response(
            "VALIDATION_ERROR", "Password must be at least 6 characters", 400
        )

    # 2) check the insurance plan with the Billing service only if one was given
    if plan_code:
        problem = check_plan_exists(plan_code)
        if problem:
            return problem

    # 3) save the patient with a hashed password
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code) "
            "VALUES (%s, %s, %s, %s, %s)",
            (name, email, phone, generate_password_hash(password), plan_code),
        )
        conn.commit()
        new_id = cursor.lastrowid
    except mysql.connector.errors.IntegrityError:
        # email column is UNIQUE, so a second registration with it fails here
        return error_response("EMAIL_EXISTS", "This email is already registered", 409)
    except mysql.connector.Error:
        return error_response("DATABASE_ERROR", "Failed to save the patient", 500)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    patient = {
        "patient_id": new_id,
        "name": name,
        "email": email,
        "phone": phone,
        "insurance_plan_code": plan_code,
        "completed_visits": 0,
    }
    return jsonify(patient), 201


@app.route("/api/patients/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    email = str(data.get("email") or "").strip()
    password = str(data.get("password") or "")

    if not email or not password:
        return error_response("VALIDATION_ERROR", "Email and password are required", 400)

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT patient_id, name, password_hash FROM patients WHERE email = %s",
            (email,),
        )
        row = cursor.fetchone()
    except mysql.connector.Error:
        return error_response("DATABASE_ERROR", "Failed to read the patient", 500)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    # same message for "no such email" and "wrong password"
    if row is None or not check_password_hash(row["password_hash"], password):
        return error_response("INVALID_CREDENTIALS", "Wrong email or password", 401)

    return jsonify({"patient_id": row["patient_id"], "name": row["name"]}), 200


@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def get_patient(patient_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits "
            "FROM patients WHERE patient_id = %s",
            (patient_id,),
        )
        row = cursor.fetchone()
    except mysql.connector.Error:
        return error_response("DATABASE_ERROR", "Failed to read the patient", 500)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    if row is None:
        return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)
    return jsonify(patient_to_json(row)), 200

@app.route("/api/patients/<int:patient_id>/visits", methods=["PUT"])
def add_visit(patient_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "UPDATE patients SET completed_visits = completed_visits + 1 "
            "WHERE patient_id = %s",
            (patient_id,),
        )
        conn.commit()
        cursor.execute(
            "SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits "
            "FROM patients WHERE patient_id = %s",
            (patient_id,),
        )
        row = cursor.fetchone()
    except mysql.connector.Error:
        return error_response("DATABASE_ERROR", "Failed to update the visits", 500)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    if row is None:
        return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)
    return jsonify(patient_to_json(row)), 200

@app.route("/api/patients/<int:patient_id>/appointments", methods=["GET"])
def patient_appointments(patient_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits "
            "FROM patients WHERE patient_id = %s",
            (patient_id,),
        )
        row = cursor.fetchone()
    except mysql.connector.Error:
        return error_response("DATABASE_ERROR", "Failed to read the patient", 500)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    if row is None:
        return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)

    try:
        resp = requests.get(
            f"{APPOINTMENT_SERVICE_URL}/api/appointments",
            params={"patient_id": patient_id},
            timeout=3,
        )
    except requests.exceptions.RequestException:
        return error_response(
            "SERVICE_UNAVAILABLE", "Appointment service is not available right now", 503
        )

    if resp.status_code != 200:
        return error_response(
            "SERVICE_UNAVAILABLE", "Appointment service gave an unexpected answer", 503
        )

    try:
        appointments = resp.json()
    except ValueError:
        return error_response(
            "SERVICE_UNAVAILABLE", "Appointment service gave an invalid answer", 503
        )

    result = patient_to_json(row)
    result["appointments"] = appointments
    return jsonify(result), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)