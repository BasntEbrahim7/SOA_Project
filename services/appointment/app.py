from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
import mysql.connector
from config import DB_CONFIG, PORT

app = Flask(__name__)


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def appointment_to_json(row):
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"],
        "created_at": row["created_at"].isoformat(sep=" "),
        "updated_at": row["updated_at"].isoformat(sep=" "),
    }


@app.errorhandler(mysql.connector.Error)
def handle_db_error(_e):
    return error_response("SERVICE_UNAVAILABLE", "Database is not available", 503)


@app.errorhandler(HTTPException)
def handle_http(e):
    codes = {400: "VALIDATION_ERROR", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return error_response(codes.get(e.code, "HTTP_ERROR"), e.description, e.code)


@app.errorhandler(Exception)
def handle_any(_e):
    return error_response("INTERNAL_ERROR", "An unexpected server error occurred", 500)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "appointment", "status": "UP"}), 200


@app.route("/api/appointments/<int:appointment_id>", methods=["GET"])
def get_appointment(appointment_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE appointment_id = %s",
            (appointment_id,),
        )
        appointment = cursor.fetchone()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    if appointment is None:
        return error_response("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
    return jsonify(appointment_to_json(appointment)), 200


@app.route("/api/appointments", methods=["GET"])
def list_appointments():
    patient_id_value = request.args.get("patient_id")
    if patient_id_value is None or not patient_id_value.isdecimal():
        return error_response("VALIDATION_ERROR", "patient_id must be a positive whole number", 400)
    patient_id = int(patient_id_value)
    if patient_id <= 0:
        return error_response("VALIDATION_ERROR", "patient_id must be a positive whole number", 400)

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE patient_id = %s "
            "ORDER BY created_at DESC, appointment_id DESC",
            (patient_id,),
        )
        appointments = cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return jsonify([appointment_to_json(row) for row in appointments]), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)