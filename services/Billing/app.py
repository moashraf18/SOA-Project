from datetime import datetime

from flask import Flask, jsonify, request
import mysql.connector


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

def get_db():
    return mysql.connector.connect(**config.DB_CONFIG)


@app.get("/health")
def health():
    return jsonify({
        "service": config.SERVICE_NAME,
        "status": "UP"
    })

@app.get("/api/billing/plans/<string:plan_code>")
def get_insurance_plan(plan_code):

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        sql = """
            SELECT plan_code, plan_name,
                   coverage_percent, max_coverage
            FROM insurance_plans
            WHERE plan_code = %s
        """

        cursor.execute(sql, (plan_code,))

        plan = cursor.fetchone()

        if plan is None:
            return error_response(
                "NOT_FOUND",
                "Insurance plan not found",
                404
            )

        plan["coverage_percent"] = float(plan["coverage_percent"])
        plan["max_coverage"] = float(plan["max_coverage"])

        return jsonify(plan), 200

    except mysql.connector.Error:
        return error_response(
            "INTERNAL_ERROR",
            "Database error",
            500
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003, debug=True)