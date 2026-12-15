from datetime import datetime
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
import mysql.connector
from config import DB_CONFIG, PORT

app = Flask(__name__)
app.json.sort_keys = False  


# Connect to the database
def get_conn():
    return mysql.connector.connect(**DB_CONFIG)

# function to return error response in JSON format
def error(status, code, message):
    
    return jsonify({"error": {"code": code, "message": message}}), status


def doctor_json(row):
    return {
        "doctor_id": row["doctor_id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "consultation_fee": float(row["consultation_fee"]),  
        "room": row["room"],
    }


def slot_json(row):
    return {
        "slot_id": row["slot_id"],
        "doctor_id": row["doctor_id"],
        "slot_date": row["slot_date"].isoformat(),                        # date -> YYYY-MM-DD
        "start_time": (datetime.min + row["start_time"]).strftime("%H:%M"),  # timedelta -> HH:MM
        "status": row["status"],
    }


def fetch_slot(cur, slot_id):
    cur.execute("SELECT * FROM slots WHERE slot_id = %s", (slot_id,))
    return cur.fetchone()


# ---------- Endpoints ----------
@app.get("/health")
def health():
    return jsonify({"service": "doctor", "status": "UP"})


@app.get("/api/doctors")
def list_doctors():
    specialty = request.args.get("specialty")
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        if specialty:
            cur.execute("SELECT * FROM doctors WHERE specialty = %s", (specialty,))
        else:
            cur.execute("SELECT * FROM doctors")
        return jsonify([doctor_json(r) for r in cur.fetchall()])
    finally:
        conn.close()


@app.get("/api/doctors/<int:doctor_id>")
def get_doctor(doctor_id):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM doctors WHERE doctor_id = %s", (doctor_id,))
        row = cur.fetchone()
        if not row:
            return error(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
        return jsonify(doctor_json(row))
    finally:
        conn.close()


@app.get("/api/doctors/<int:doctor_id>/slots")
def doctor_slots(doctor_id):
    date = request.args.get("date")
    if date:
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            return error(400, "VALIDATION_ERROR", "date must be YYYY-MM-DD")

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT doctor_id FROM doctors WHERE doctor_id = %s", (doctor_id,))
        if not cur.fetchone():
            return error(404, "NOT_FOUND", f"Doctor {doctor_id} not found")

        sql = "SELECT * FROM slots WHERE doctor_id = %s AND status = 'AVAILABLE'"
        params = [doctor_id]
        if date:
            sql += " AND slot_date = %s"
            params.append(date)
        sql += " ORDER BY slot_date, start_time"
        cur.execute(sql, params)
        return jsonify([slot_json(r) for r in cur.fetchall()])
    finally:
        conn.close()


@app.get("/api/slots/<int:slot_id>")
def get_slot(slot_id):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        row = fetch_slot(cur, slot_id)
        if not row:
            return error(404, "NOT_FOUND", f"Slot {slot_id} not found")
        return jsonify(slot_json(row))
    finally:
        conn.close()


@app.put("/api/slots/<int:slot_id>/reserve")
def reserve_slot(slot_id):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        # UPDATE واحد بشرط، من غير قراءة قبله (يمنع الحجز المزدوج)
        cur.execute(
            "UPDATE slots SET status='BOOKED' WHERE slot_id=%s AND status='AVAILABLE'",
            (slot_id,),
        )
        changed = cur.rowcount
        conn.commit()
        if changed == 0:
            if not fetch_slot(cur, slot_id):
                return error(404, "NOT_FOUND", f"Slot {slot_id} not found")
            return error(409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked")
        return jsonify(slot_json(fetch_slot(cur, slot_id)))
    finally:
        conn.close()


@app.put("/api/slots/<int:slot_id>/release")
def release_slot(slot_id):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "UPDATE slots SET status='AVAILABLE' WHERE slot_id=%s AND status='BOOKED'",
            (slot_id,),
        )
        changed = cur.rowcount
        conn.commit()
        if changed == 0:
            if not fetch_slot(cur, slot_id):
                return error(404, "NOT_FOUND", f"Slot {slot_id} not found")
            return error(409, "INVALID_STATUS", f"Slot {slot_id} is not booked")
        return jsonify(slot_json(fetch_slot(cur, slot_id)))
    finally:
        conn.close()


@app.errorhandler(mysql.connector.Error)
def handle_db_error(e):
    return error(503, "SERVICE_UNAVAILABLE", "Database is unavailable")


@app.errorhandler(HTTPException)
def handle_http(e):
    codes = {400: "VALIDATION_ERROR", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return error(e.code, codes.get(e.code, "HTTP_ERROR"), e.description)


@app.errorhandler(Exception)
def handle_any(e):
    return error(500, "INTERNAL_ERROR", "Unexpected server error")


if __name__ == "__main__":
    app.run(port=PORT, debug=False)