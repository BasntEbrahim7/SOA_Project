from decimal import Decimal, ROUND_HALF_UP
import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from config import (
    BOOKING_FEE,
    DB_CONFIG,
    DOCTOR_SERVICE_URL,
    LOYALTY_DISCOUNT_PERCENT,
    LOYALTY_THRESHOLD,
    PATIENT_SERVICE_URL,
    PORT,
)

app = Flask(__name__)

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status

@app.errorhandler(HTTPException)
def handle_http(e):
    codes = {400: "VALIDATION_ERROR", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return error_response(codes.get(e.code, "HTTP_ERROR"), e.description, e.code)

@app.errorhandler(mysql.connector.Error)
def handle_db_error(_e):
    return error_response("SERVICE_UNAVAILABLE", "Database is not available", 503)

@app.errorhandler(Exception)
def handle_any(_e):
    return error_response("INTERNAL_ERROR", "An unexpected server error occurred", 500)

def round2(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def is_positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0

def call_service(url, not_found_message, service_name):
    try:
        response = requests.get(url, timeout=3)
    except requests.exceptions.RequestException:
        return None, error_response(
            "SERVICE_UNAVAILABLE", f"{service_name} service is not available right now", 503
        )

    if response.status_code == 404:
        return None, error_response("NOT_FOUND", not_found_message, 404)
    if response.status_code != 200:
        return None, error_response(
            "SERVICE_UNAVAILABLE", f"{service_name} service gave an unexpected answer", 503
        )

    try:
        return response.json(), None
    except ValueError:
        return None, error_response(
            "SERVICE_UNAVAILABLE", f"{service_name} service gave an invalid answer", 503
        )


def find_plan(plan_code):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT plan_code, plan_name, coverage_percent, max_coverage "
            "FROM insurance_plans WHERE plan_code = %s",
            (plan_code,),
        )
        return cursor.fetchone()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def invoice_to_json(row):
    return {
        "invoice_id": row["invoice_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "consultation_fee": float(round2(Decimal(str(row["consultation_fee"])))),
        "loyalty_discount": float(round2(Decimal(str(row["loyalty_discount"])))),
        "insurance_covered": float(round2(Decimal(str(row["insurance_covered"])))),
        "booking_fee": float(round2(Decimal(str(row["booking_fee"])))),
        "total": float(round2(Decimal(str(row["total"])))),
        "status": row["status"],
        "created_at": row["created_at"].isoformat(sep=" "),
    }


def calculate_price(patient_id, doctor_id):
    doctor, problem = call_service(
        f"{DOCTOR_SERVICE_URL}/api/doctors/{doctor_id}",
        f"Doctor {doctor_id} not found",
        "Doctor",
    )
    if problem:
        return None, problem

    patient, problem = call_service(
        f"{PATIENT_SERVICE_URL}/api/patients/{patient_id}",
        f"Patient {patient_id} not found",
        "Patient",
    )
    if problem:
        return None, problem

    fee = Decimal(str(doctor["consultation_fee"]))
    plan_code = patient["insurance_plan_code"]

    loyalty_discount = Decimal("0.00")
    if patient["completed_visits"] >= LOYALTY_THRESHOLD:
        loyalty_discount = round2(fee * Decimal(LOYALTY_DISCOUNT_PERCENT) / Decimal(100))

    after_discount = fee - loyalty_discount

    insurance_covered = Decimal("0.00")
    if plan_code:
        plan = find_plan(plan_code)
        if plan:
            covered = after_discount * Decimal(str(plan["coverage_percent"])) / Decimal(100)
            insurance_covered = round2(min(covered, Decimal(str(plan["max_coverage"]))))

    booking_fee = Decimal(BOOKING_FEE)
    total = after_discount - insurance_covered + booking_fee

    return {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": float(round2(fee)),
        "loyalty_discount": float(loyalty_discount),
        "insurance_plan": plan_code,
        "insurance_covered": float(insurance_covered),
        "booking_fee": float(round2(booking_fee)),
        "total": float(round2(total)),
    }, None


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "billing", "status": "UP"}), 200

@app.route("/api/billing/plans/<plan_code>", methods=["GET"])
def get_plan(plan_code):
    plan = find_plan(plan_code)
    if not plan:
        return error_response("NOT_FOUND", f"Insurance plan '{plan_code}' not found", 404)

    plan["coverage_percent"] = round(float(plan["coverage_percent"]), 2)
    plan["max_coverage"] = round(float(plan["max_coverage"]), 2)
    return jsonify(plan), 200

@app.route("/api/billing/quote", methods=["POST"])
def quote():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")
    if not is_positive_int(patient_id) or not is_positive_int(doctor_id):
        return error_response(
            "VALIDATION_ERROR", "patient_id and doctor_id must be positive whole numbers", 400
        )

    price, problem = calculate_price(patient_id, doctor_id)
    if problem:
        return problem

    return jsonify(price), 200


@app.route("/api/billing/invoices", methods=["POST"])
def create_invoice():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    appointment_id = data.get("appointment_id")
    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")
    if not all(is_positive_int(value) for value in (appointment_id, patient_id, doctor_id)):
        return error_response(
            "VALIDATION_ERROR",
            "appointment_id, patient_id and doctor_id must be positive whole numbers",
            400,
        )

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT invoice_id FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        if cursor.fetchone():
            return error_response(
                "INVOICE_EXISTS",
                f"Appointment {appointment_id} already has an invoice",
                409,
            )

        price, problem = calculate_price(patient_id, doctor_id)
        if problem:
            return problem

        cursor.execute(
            "INSERT INTO invoices "
            "(appointment_id, patient_id, consultation_fee, loyalty_discount, "
            "insurance_covered, booking_fee, total) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                appointment_id,
                patient_id,
                Decimal(str(price["consultation_fee"])),
                Decimal(str(price["loyalty_discount"])),
                Decimal(str(price["insurance_covered"])),
                Decimal(str(price["booking_fee"])),
                Decimal(str(price["total"])),
            ),
        )
        conn.commit()
        cursor.execute(
            "SELECT invoice_id, appointment_id, patient_id, consultation_fee, "
            "loyalty_discount, insurance_covered, booking_fee, total, status, created_at "
            "FROM invoices WHERE invoice_id = %s",
            (cursor.lastrowid,),
        )
        invoice = cursor.fetchone()
    except mysql.connector.errors.IntegrityError as e:
        if e.errno == 1062:
            return error_response(
                "INVOICE_EXISTS",
                f"Appointment {appointment_id} already has an invoice",
                409,
            )
        raise
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return jsonify(invoice_to_json(invoice)), 201


@app.route("/api/billing/invoices/<int:appointment_id>", methods=["GET"])
def get_invoice(appointment_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT invoice_id, appointment_id, patient_id, consultation_fee, "
            "loyalty_discount, insurance_covered, booking_fee, total, status, created_at "
            "FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        invoice = cursor.fetchone()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    if invoice is None:
        return error_response(
            "NOT_FOUND", f"Invoice for appointment {appointment_id} not found", 404
        )
    return jsonify(invoice_to_json(invoice)), 200


@app.route("/api/billing/invoices/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_invoice(appointment_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "UPDATE invoices SET status = 'CANCELLED' "
            "WHERE appointment_id = %s AND status = 'ISSUED'",
            (appointment_id,),
        )
        changed = cursor.rowcount
        if changed:
            conn.commit()

        cursor.execute(
            "SELECT invoice_id, appointment_id, patient_id, consultation_fee, "
            "loyalty_discount, insurance_covered, booking_fee, total, status, created_at "
            "FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        invoice = cursor.fetchone()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    if invoice is None:
        return error_response(
            "NOT_FOUND", f"Invoice for appointment {appointment_id} not found", 404
        )
    if not changed:
        return error_response(
            "INVALID_STATUS", f"Invoice for appointment {appointment_id} is not issued", 409
        )
    return jsonify(invoice_to_json(invoice)), 200



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)