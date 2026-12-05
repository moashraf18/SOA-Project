from datetime import datetime

from flask import Flask, jsonify, request

import config

app = Flask(__name__)

def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(404)
def handle_404(e):
    return error_response("NOT_FOUND", "Resource not found", 404)


@app.errorhandler(405)
def handle_405(e):
    return error_response("VALIDATION_ERROR", "Method not allowed", 405)


@app.errorhandler(500)
def handle_500(e):
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


@app.get("/health")
def health():
    return jsonify({
        "service": config.SERVICE_NAME,
        "status": "UP"
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False)