from flask import Flask, jsonify
import mysql.connector
from config import DB_CONFIG, PORT

app = Flask(__name__)


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(404)
def handle_404(_e):
    return error_response("NOT_FOUND", "The requested resource was not found", 404)


@app.errorhandler(500)
def handle_500(_e):
    return error_response("INTERNAL_ERROR", "An unexpected server error occurred", 500)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "billing", "status": "UP"}), 200


@app.route("/api/billing/plans/<plan_code>", methods=["GET"])
def get_plan(plan_code):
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
        plan = cursor.fetchone()
        if not plan:
            return error_response(
                "NOT_FOUND", f"Insurance plan '{plan_code}' not found", 404
            )

        # Convert MySQL DECIMAL values to float so jsonify can serialize them
        plan["coverage_percent"] = round(float(plan["coverage_percent"]), 2)
        plan["max_coverage"] = round(float(plan["max_coverage"]), 2)
        return jsonify(plan), 200
    except mysql.connector.Error:
        return error_response("DATABASE_ERROR", "Failed to query insurance plans", 500)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)