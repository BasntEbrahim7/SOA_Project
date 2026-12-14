import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from config import (
    APPOINTMENT_SERVICE_URL,BILLING_SERVICE_URL,CLINIC_NAME,
    DB_CONFIG,DOCTOR_SERVICE_URL,PATIENT_SERVICE_URL,PORT,
)

app = Flask(__name__)
app.json.sort_keys = False

VALID_TYPES = ("CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED")
TYPE_WORDS = {
    "CONFIRMED": "confirmed",
    "CANCELLED": "cancelled",
    "COMPLETED": "completed",
    "RESCHEDULED": "rescheduled",
}


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def is_positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


class ServiceError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def call_service(url, what, service=None):
    service = service or what
    try:
        resp = requests.get(url, timeout=3)
    except requests.exceptions.RequestException:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", f"{service} service is not available right now")

    if resp.status_code == 404:
        raise ServiceError(404, "NOT_FOUND", f"{what} not found")
    if resp.status_code != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", f"{service} service gave an unexpected answer")
    try:
        return resp.json()
    except ValueError:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", f"{service} service gave an invalid answer")


def safe_print(text):
    try:
        print(text, flush=True)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode("ascii"), flush=True)


def build_messages(ntype, appointment_id, patient, doctor, slot, total):
    word = TYPE_WORDS[ntype]
    first_name = patient["name"].split()[0] if patient["name"].strip() else "Patient"
    doc_name, room = doctor["name"], doctor["room"]
    date, time = slot["slot_date"], slot["start_time"]

    subject = f"[{CLINIC_NAME}] Appointment #{appointment_id} {word}"

    if ntype == "CONFIRMED":
        body = (f"Dear {first_name}, your appointment with {doc_name} is on {date} " f"at {time}, room {room}. Amount due: {total:.2f} EGP.")
        sms = f"{CLINIC_NAME}: Appt #{appointment_id} {word} {date} {time}. Pay {total:.2f} EGP."
    elif ntype == "CANCELLED":
        body = (f"Dear {first_name}, your appointment with {doc_name} on {date} "
                f"at {time} has been cancelled.")
        sms = f"{CLINIC_NAME}: Appt #{appointment_id} {word} ({date} {time})."
    elif ntype == "COMPLETED":
        body = (f"Dear {first_name}, your visit with {doc_name} on {date} "
                f"at {time} is completed. Thank you for choosing {CLINIC_NAME}.")
        sms = f"{CLINIC_NAME}: Appt #{appointment_id} {word}. Thank you."
    else:  # RESCHEDULED
        body = (f"Dear {first_name}, your appointment with {doc_name} has been moved to "
                f"{date} at {time}, room {room}.")
        sms = f"{CLINIC_NAME}: Appt #{appointment_id} {word} to {date} {time}."

    email_text = f"EMAIL TO: {patient['email']}\nSubject: {subject}\nBody: {body}"
    sms_text = f"SMS TO: {patient['phone']} | {sms}"
    return email_text, sms_text


def notification_to_json(row):
    return {
        "notification_id": row["notification_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "channel": row["channel"],
        "type": row["type"],
        "message": row["message"],
        "sent_at": row["sent_at"].isoformat(sep=" "),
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
    return jsonify({"service": "notification", "status": "UP"}), 200


@app.route("/api/notifications/send", methods=["POST"])
def send_notification():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    appointment_id = data.get("appointment_id")
    ntype = data.get("type")
    if not is_positive_int(appointment_id):
        return error_response("VALIDATION_ERROR", "appointment_id must be a positive whole number", 400)
    if ntype not in VALID_TYPES:
        return error_response(
            "VALIDATION_ERROR", f"type must be one of {', '.join(VALID_TYPES)}", 400
        )

    try:
        appointment = call_service(
            f"{APPOINTMENT_SERVICE_URL}/api/appointments/{appointment_id}", "Appointment")
        patient = call_service(
            f"{PATIENT_SERVICE_URL}/api/patients/{appointment['patient_id']}", "Patient")
        doctor = call_service(
            f"{DOCTOR_SERVICE_URL}/api/doctors/{appointment['doctor_id']}", "Doctor")
        slot = call_service(
            f"{DOCTOR_SERVICE_URL}/api/slots/{appointment['slot_id']}", "Slot", "Doctor")
        total = None
        if ntype == "CONFIRMED":
            invoice = call_service(
                f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}", "Invoice", "Billing")
            total = float(invoice["total"])
        patient_id = appointment["patient_id"]
        email_text, sms_text = build_messages(ntype, appointment_id, patient, doctor, slot, total)
    except ServiceError as e:
        return error_response(e.code, e.message, e.status)
    except (KeyError, TypeError, ValueError):
        return error_response("SERVICE_UNAVAILABLE", "A service gave an incomplete answer", 503)

    
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        for channel, message in (("EMAIL", email_text), ("SMS", sms_text)):
            cursor.execute(
                "INSERT INTO notification_log (appointment_id, patient_id, channel, type, message) "
                "VALUES (%s, %s, %s, %s, %s)",
                (appointment_id, patient_id, channel, ntype, message),
            )
        conn.commit()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
            
    safe_print(email_text)
    safe_print(sms_text)

    return jsonify({"logged": 2}), 201


@app.route("/api/notifications", methods=["GET"])
def list_notifications():
    value = request.args.get("patient_id")
    if value is None or not value.isdecimal() or int(value) <= 0:
        return error_response("VALIDATION_ERROR", "patient_id must be a positive whole number", 400)
    patient_id = int(value)
    try:
        call_service(f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}", "Patient")
    except ServiceError as e:
        return error_response(e.code, e.message, e.status)
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT notification_id, appointment_id, patient_id, channel, type, message, sent_at "
            "FROM notification_log WHERE patient_id = %s "
            "ORDER BY sent_at DESC, notification_id DESC",
            (patient_id,),
        )
        rows = cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return jsonify([notification_to_json(r) for r in rows]), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)