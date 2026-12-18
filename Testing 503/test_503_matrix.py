"""503 test matrix (Member 4).

Stops ONE service at a time and checks that every other service that depends on it
answers with a clean JSON 503 (never a crash, never an HTML page), and that the
compensation rules held (nothing left half done).

How to run
  1. Reload the database (schema.sql, sample_data.sql, create_user.sql): the script books
     and cancels real slots, so it needs the fresh sample data.
  2. Start all 5 services (ports 5001 to 5005).
  3. pip install requests     then     python test_503_matrix.py
  4. When the script asks, press Ctrl+C in the window of the named service to stop it,
     press Enter here, wait for the checks, then start the service again and press Enter.

Result: a table in the console and a file  503_test_log.md  (the Phase 3 deliverable).
"""
import time
from datetime import datetime

import requests

PORTS = {"appointment": 5001, "doctor": 5002, "billing": 5003, "patient": 5004, "notification": 5005}
BASE = {name: f"http://127.0.0.1:{port}" for name, port in PORTS.items()}
A, D, B, P, N = (BASE[x] for x in ("appointment", "doctor", "billing", "patient", "notification"))

results = []      # (stopped service, check, expected, got, passed)
ctx = {}          # fixtures created at the start


# ------------------------------------------------------------------ stop / start prompts
def wait_stopped(name):
    input(f"\n>>> STOP the {name.upper()} service now (Ctrl+C in its window, port {PORTS[name]}), then press Enter... ")


def wait_started(name):
    input(f">>> START the {name.upper()} service again, then press Enter... ")


# ---------------------------------------------------------------------------- helpers
def call(method, url, **kw):
    try:
        r = requests.request(method, url, timeout=15, **kw)
    except requests.exceptions.RequestException as e:
        return None, None, f"no reply ({type(e).__name__})"
    try:
        data = r.json()
    except ValueError:
        data = None
    return r.status_code, data, r.headers.get("Content-Type", "")


def record(stopped, check, expected, got, passed):
    results.append((stopped, check, expected, got, passed))
    print(("  PASS  " if passed else "  FAIL  ") + f"{check}   (expected {expected}, got {got})")


def expect_503(stopped, check, method, url, **kw):
    status, data, ctype = call(method, url, **kw)
    code = data.get("error", {}).get("code") if isinstance(data, dict) else None
    ok = status == 503 and code == "SERVICE_UNAVAILABLE" and "json" in (ctype or "").lower()
    got = f"{status} {code}" if data is not None else f"{status} NOT JSON ({ctype})"
    record(stopped, check, "503 SERVICE_UNAVAILABLE (JSON)", got, ok)


def expect_state(stopped, check, actual, wanted):
    record(stopped, check, wanted, actual, actual == wanted)


def appt_status(appointment_id):
    return (call("GET", f"{A}/api/appointments/{appointment_id}")[1] or {}).get("status")


def slot_status(slot_id):
    return (call("GET", f"{D}/api/slots/{slot_id}")[1] or {}).get("status")


def free_slots(doctor_id):
    return [s["slot_id"] for s in (call("GET", f"{D}/api/doctors/{doctor_id}/slots")[1] or [])]


def book(patient_id, doctor_id, slot_id):
    status, data, _ = call("POST", f"{A}/api/appointments/book",
                           json={"patient_id": patient_id, "doctor_id": doctor_id, "slot_id": slot_id, "reason": "503 test"})
    if status != 201:
        raise SystemExit(f"Setup failed: booking slot {slot_id} returned {status} {data}. Reload the database and retry.")
    return data["appointment_id"]


# ------------------------------------------------------------------------------ setup
def setup():
    print("Checking that all 5 services are up...")
    for name in PORTS:
        status, _, _ = call("GET", f"{BASE[name]}/health")
        if status != 200:
            raise SystemExit(f"{name} service (port {PORTS[name]}) is not answering /health. Start all 5 services first.")

    email = f"t503-{int(time.time())}@test.com"
    status, data, _ = call("POST", f"{P}/api/patients/register",
                           json={"name": "Matrix Tester", "email": email, "phone": "01099999999",
                                 "password": "secret1", "insurance_plan_code": "GOLD"})
    if status != 201:
        raise SystemExit(f"Setup failed: register returned {status} {data}")
    ctx["patient"] = data["patient_id"]

    s1 = free_slots(1)
    s4 = free_slots(4)
    if len(s1) < 3 or len(s4) < 2 or not free_slots(2) or not free_slots(3) or not free_slots(5):
        raise SystemExit("Not enough free slots. Reload the database (schema.sql + sample_data.sql) and run again.")

    ctx["a_slot"], ctx["a_target"], ctx["free_slot"] = s1[0], s1[1], s1[2]     # doctor 1
    ctx["appt_a"] = book(ctx["patient"], 1, ctx["a_slot"])                      # kept CONFIRMED by every 503 test
    ctx["appt_c"] = book(ctx["patient"], 2, free_slots(2)[0])                   # used by notification-down: cancel
    ctx["appt_d"] = book(ctx["patient"], 3, free_slots(3)[0])                   # used by notification-down: complete
    ctx["e_slot"], ctx["e_target"] = s4[0], s4[1]                               # doctor 4
    ctx["appt_e"] = book(ctx["patient"], 4, ctx["e_slot"])                      # used by notification-down: reschedule
    ctx["doc5_slot"] = free_slots(5)[0]
    ctx["date"] = call("GET", f"{D}/api/slots/{ctx['a_slot']}")[1]["slot_date"]
    print(f"Fixtures ready: patient {ctx['patient']}, appointments {ctx['appt_a']}, {ctx['appt_c']}, {ctx['appt_d']}, {ctx['appt_e']}.")


# ---------------------------------------------------------------------- the matrix
def doctor_down():
    s = "Doctor"
    pid, a = ctx["patient"], ctx["appt_a"]
    expect_503(s, "Appointment: book", "POST", f"{A}/api/appointments/book",
               json={"patient_id": pid, "doctor_id": 1, "slot_id": ctx["free_slot"], "reason": "x"})
    expect_503(s, "Appointment: cancel", "PUT", f"{A}/api/appointments/{a}/cancel")
    expect_state(s, "  appointment still CONFIRMED after failed cancel", appt_status(a), "CONFIRMED")
    expect_503(s, "Appointment: reschedule", "PUT", f"{A}/api/appointments/{a}/reschedule", json={"new_slot_id": ctx["a_target"]})
    expect_state(s, "  appointment still CONFIRMED after failed reschedule", appt_status(a), "CONFIRMED")
    expect_503(s, "Appointment: doctor day list (F1)", "GET", f"{A}/api/appointments?doctor_id=1&date={ctx['date']}")
    expect_503(s, "Billing: quote", "POST", f"{B}/api/billing/quote", json={"patient_id": pid, "doctor_id": 1})
    expect_503(s, "Billing: create invoice", "POST", f"{B}/api/billing/invoices",
               json={"appointment_id": 990001, "patient_id": pid, "doctor_id": 1})
    expect_503(s, "Notification: send", "POST", f"{N}/api/notifications/send", json={"appointment_id": a, "type": "CANCELLED"})


def patient_down():
    s = "Patient"
    pid, a = ctx["patient"], ctx["appt_a"]
    expect_503(s, "Appointment: book", "POST", f"{A}/api/appointments/book",
               json={"patient_id": pid, "doctor_id": 1, "slot_id": ctx["free_slot"], "reason": "x"})
    expect_state(s, "  slot untouched after failed book", slot_status(ctx["free_slot"]), "AVAILABLE")
    expect_503(s, "Appointment: complete", "PUT", f"{A}/api/appointments/{a}/complete")
    expect_state(s, "  appointment still CONFIRMED (visit not lost)", appt_status(a), "CONFIRMED")
    expect_503(s, "Appointment: doctor day list (F1, needs patient names)", "GET", f"{A}/api/appointments?doctor_id=1&date={ctx['date']}")
    expect_503(s, "Billing: quote", "POST", f"{B}/api/billing/quote", json={"patient_id": pid, "doctor_id": 1})
    expect_503(s, "Notification: send", "POST", f"{N}/api/notifications/send", json={"appointment_id": a, "type": "CANCELLED"})


def billing_down():
    s = "Billing"
    pid, a = ctx["patient"], ctx["appt_a"]
    expect_503(s, "Patient: register with insurance plan", "POST", f"{P}/api/patients/register",
               json={"name": "No Billing", "email": f"nb-{int(time.time())}@test.com", "phone": "01088888888",
                     "password": "secret1", "insurance_plan_code": "GOLD"})
    expect_503(s, "Appointment: book", "POST", f"{A}/api/appointments/book",
               json={"patient_id": pid, "doctor_id": 1, "slot_id": ctx["free_slot"], "reason": "x"})
    expect_state(s, "  slot released again (compensation)", slot_status(ctx["free_slot"]), "AVAILABLE")
    expect_503(s, "Appointment: cancel", "PUT", f"{A}/api/appointments/{a}/cancel")
    expect_state(s, "  appointment back to CONFIRMED", appt_status(a), "CONFIRMED")
    expect_state(s, "  slot back to BOOKED", slot_status(ctx["a_slot"]), "BOOKED")
    expect_503(s, "Notification: send CONFIRMED (needs the invoice)", "POST", f"{N}/api/notifications/send",
               json={"appointment_id": a, "type": "CONFIRMED"})


def appointment_down():
    s = "Appointment"
    expect_503(s, "Patient: GET appointments", "GET", f"{P}/api/patients/{ctx['patient']}/appointments")
    expect_503(s, "Notification: send", "POST", f"{N}/api/notifications/send", json={"appointment_id": ctx["appt_a"], "type": "CANCELLED"})


def notification_down():
    s = "Notification"
    pid = ctx["patient"]

    def expect_failed(check, method, url, wanted_status, **kw):
        status, data, _ = call(method, url, **kw)
        ok = status == wanted_status and isinstance(data, dict) and data.get("notification") == "FAILED"
        record(s, check, f"{wanted_status} + notification FAILED", f"{status} {data.get('notification') if isinstance(data, dict) else None}", ok)

    expect_failed("Appointment: book still succeeds", "POST", f"{A}/api/appointments/book", 201,
                  json={"patient_id": pid, "doctor_id": 5, "slot_id": ctx["doc5_slot"], "reason": "x"})
    expect_failed("Appointment: cancel still succeeds", "PUT", f"{A}/api/appointments/{ctx['appt_c']}/cancel", 200)
    expect_failed("Appointment: complete still succeeds", "PUT", f"{A}/api/appointments/{ctx['appt_d']}/complete", 200)
    expect_failed("Appointment: reschedule still succeeds", "PUT", f"{A}/api/appointments/{ctx['appt_e']}/reschedule", 200,
                  json={"new_slot_id": ctx["e_target"]})


MATRIX = [("doctor", doctor_down), ("patient", patient_down), ("billing", billing_down),
          ("appointment", appointment_down), ("notification", notification_down)]


def write_log():
    passed = sum(1 for r in results if r[4])
    lines = ["# 503 test log", "", f"Run on {datetime.now():%Y-%m-%d %H:%M}. {passed} of {len(results)} checks passed.", "",
             "| Service stopped | Check | Expected | Got | Result |", "|---|---|---|---|---|"]
    for stopped, check, expected, got, ok in results:
        lines.append(f"| {stopped} | {check.strip()} | {expected} | {got} | {'PASS' if ok else 'FAIL'} |")
    open("503_test_log.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"\n{passed} of {len(results)} checks passed. Log written to 503_test_log.md")


def main():
    setup()
    for name, run in MATRIX:
        print(f"\n=== {name.upper()} stopped ===")
        wait_stopped(name)
        run()
        wait_started(name)
    write_log()


if __name__ == "__main__":
    main()
