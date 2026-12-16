from datetime import datetime
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
import mysql.connector
import requests
from config import (
    DB_CONFIG, PORT,
    DOCTOR_SERVICE_URL, BILLING_SERVICE_URL,
    PATIENT_SERVICE_URL, NOTIFICATION_SERVICE_URL,
)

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

class ServiceError(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message


def call_service(method, url, **kwargs):
    try:
        resp = requests.request(method, url, timeout=3, **kwargs)
    except (requests.ConnectionError, requests.Timeout):
        raise ServiceError(503, "SERVICE_UNAVAILABLE", f"Service unavailable: {url}")
    try:
        data = resp.json()
    except ValueError:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", f"Bad response from {url}")
    if resp.status_code >= 400:
        err = data.get("error", {}) if isinstance(data, dict) else {}
        raise ServiceError(resp.status_code,
                           err.get("code", "SERVICE_UNAVAILABLE"),
                           err.get("message", "Downstream service error"))
    return data


def is_positive_int(v):
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def compensate(appointment_id, slot_id):
    set_status(appointment_id, "CANCELLED", "CONFIRMED")
    for url in (f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release",
                f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}/cancel"):
        try:
            call_service("PUT", url)
        except ServiceError:
            pass


def set_status(appointment_id, new_status, old_status):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s",
            (new_status, appointment_id, old_status),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        cursor.close()
        conn.close()


def load_appointment(appointment_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE appointment_id = %s",
            (appointment_id,),
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def doctor_filter(doctor_id_value, date_value):
    if not doctor_id_value.isdecimal() or int(doctor_id_value) <= 0:
        return error_response("VALIDATION_ERROR",
                              "doctor_id must be a positive whole number", 400)
    if not date_value:
        return error_response("VALIDATION_ERROR", "date is required", 400)
    try:
        datetime.strptime(date_value, "%Y-%m-%d")
    except ValueError:
        return error_response("VALIDATION_ERROR", "date must be YYYY-MM-DD", 400)

    doctor_id = int(doctor_id_value)
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE doctor_id = %s",
            (doctor_id,),
        )
        rows = cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    result = []
    try:
        for row in rows:
            slot = call_service("GET", f"{DOCTOR_SERVICE_URL}/api/slots/{row['slot_id']}")
            if slot["slot_date"] != date_value:
                continue
            patient = call_service("GET", f"{PATIENT_SERVICE_URL}/api/patients/{row['patient_id']}")
            item = appointment_to_json(row)
            item["patient_name"] = patient["name"]
            item["slot_date"] = slot["slot_date"]
            item["start_time"] = slot["start_time"]
            result.append(item)
    except ServiceError as e:
        return error_response(e.code, e.message, e.status)

    result.sort(key=lambda a: a["start_time"])
    return jsonify(result), 200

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
    doctor_id_value = request.args.get("doctor_id")
    if doctor_id_value is not None:
        return doctor_filter(doctor_id_value, request.args.get("date"))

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


@app.route("/api/appointments/book", methods=["POST"])
def book():
    body = request.get_json(silent=True) or {}


    for field in ("patient_id", "doctor_id", "slot_id", "reason"):
        if field not in body:
            return error_response("VALIDATION_ERROR", f"{field} is required", 400)
    for field in ("patient_id", "doctor_id", "slot_id"):
        if not is_positive_int(body[field]):
            return error_response("VALIDATION_ERROR", f"{field} must be a positive integer", 400)
    patient_id, doctor_id, slot_id = body["patient_id"], body["doctor_id"], body["slot_id"]
    reason = body["reason"]

    try:

        call_service("GET", f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}")


        slot = call_service("GET", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}")
        if slot["doctor_id"] != doctor_id:
            return error_response("VALIDATION_ERROR",
                                  f"Slot {slot_id} does not belong to doctor {doctor_id}", 400)


        call_service("PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/reserve")
    except ServiceError as e:
        return error_response(e.code, e.message, e.status)


    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status) "
            "VALUES (%s, %s, %s, %s, 'CONFIRMED')",
            (patient_id, doctor_id, slot_id, reason),
        )
        conn.commit()
        appointment_id = cur.lastrowid
    except mysql.connector.Error:
        try:
            call_service("PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release")
        except ServiceError:
            pass
        return error_response("SERVICE_UNAVAILABLE", "Database is not available", 503)
    finally:
        if conn:
            conn.close()


    try:
        invoice = call_service(
            "POST", f"{BILLING_SERVICE_URL}/api/billing/invoices",
            json={"appointment_id": appointment_id,
                  "patient_id": patient_id, "doctor_id": doctor_id},
        )
    except ServiceError:
        compensate(appointment_id, slot_id)
        return error_response("SERVICE_UNAVAILABLE",
                              "Could not create the invoice; booking was rolled back", 503)


    try:
        call_service(
            "POST", f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CONFIRMED"},
        )
        notification = "SENT"
    except ServiceError:
        notification = "FAILED"


    try:
        doc = call_service("GET", f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}")
        doctor_info = {"doctor_id": doc["doctor_id"], "name": doc["name"], "room": doc["room"]}
    except ServiceError:
        doctor_info = {"doctor_id": doctor_id}


    return jsonify({
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": doctor_info,
        "slot": {"slot_id": slot["slot_id"], "slot_date": slot["slot_date"],
                 "start_time": slot["start_time"]},
        "invoice": {"total": invoice.get("total"),
                    "insurance_covered": invoice.get("insurance_covered"),
                    "booking_fee": invoice.get("booking_fee")},
        "notification": notification,
    }), 201


@app.route("/api/appointments/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_appointment(appointment_id):
    appointment = load_appointment(appointment_id)
    if appointment is None:
        return error_response("NOT_FOUND", f"Appointment {appointment_id} not found", 404)

    message = f"Appointment {appointment_id} is {appointment['status']}, only CONFIRMED can be cancelled"
    if appointment["status"] != "CONFIRMED":
        return error_response("INVALID_STATUS", message, 409)

    slot_id = appointment["slot_id"]
    if not set_status(appointment_id, "CANCELLED", "CONFIRMED"):
        return error_response("INVALID_STATUS", message, 409)

    try:
        call_service("PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/release")
    except ServiceError as e:
        if e.status != 409:
            set_status(appointment_id, "CONFIRMED", "CANCELLED")
            return error_response("SERVICE_UNAVAILABLE",
                                  "Could not release the slot, nothing was cancelled", 503)

    try:
        call_service("PUT", f"{BILLING_SERVICE_URL}/api/billing/invoices/{appointment_id}/cancel")
    except ServiceError as e:
        if e.status not in (404, 409):
            try:
                call_service("PUT", f"{DOCTOR_SERVICE_URL}/api/slots/{slot_id}/reserve")
                set_status(appointment_id, "CONFIRMED", "CANCELLED")
            except ServiceError:
                return error_response("SERVICE_UNAVAILABLE",
                                      "Appointment cancelled but the invoice could not be cancelled", 503)
            return error_response("SERVICE_UNAVAILABLE",
                                  "Could not cancel the invoice, nothing was cancelled", 503)

    try:
        call_service(
            "POST", f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CANCELLED"},
        )
        notification = "SENT"
    except ServiceError:
        notification = "FAILED"

    result = appointment_to_json(load_appointment(appointment_id))
    result["notification"] = notification
    return jsonify(result), 200


@app.route("/api/appointments/<int:appointment_id>/complete", methods=["PUT"])
def complete_appointment(appointment_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "UPDATE appointments SET status = 'COMPLETED' "
            "WHERE appointment_id = %s AND status = 'CONFIRMED'",
            (appointment_id,),
        )
        changed = cursor.rowcount
        conn.commit()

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
    if not changed:
        return error_response(
            "INVALID_STATUS",
            f"Appointment {appointment_id} is {appointment['status']}, only CONFIRMED can be completed",
            409,
        )

    try:
        call_service("PUT", f"{PATIENT_SERVICE_URL}/api/patients/{appointment['patient_id']}/visits")
    except ServiceError as e:
        revert_complete(appointment_id)
        return error_response(e.code, e.message, e.status)

    try:
        call_service(
            "POST", f"{NOTIFICATION_SERVICE_URL}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "COMPLETED"},
        )
        notification = "SENT"
    except ServiceError:
        notification = "FAILED"

    result = appointment_to_json(appointment)
    result["notification"] = notification
    return jsonify(result), 200


def revert_complete(appointment_id):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE appointments SET status = 'CONFIRMED' "
            "WHERE appointment_id = %s AND status = 'COMPLETED'",
            (appointment_id,),
        )
        conn.commit()
    except mysql.connector.Error:
        pass
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)
