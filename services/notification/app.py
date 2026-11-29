from flask import Flask, jsonify
from config import PORT

app = Flask(__name__)


@app.errorhandler(404)
def handle_404(_e):
    return jsonify({"error": {"code": "NOT_FOUND", "message": "Resource not found"}}), 404


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": "notification", "status": "UP"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)