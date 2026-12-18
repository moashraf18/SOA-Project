# MediBook-9 — Clinic Appointment & Billing System

**Course:** IS434 Service-Oriented Architecture
**Faculty of Computers and Artificial Intelligence — Cairo University**
**Team number:** `T = 9`

| Team parameter | Value for T = 9 |
| :--- | :--- |
| Clinic name | MediBook-9 |
| Booking fee (EGP) | 29.00 |
| Loyalty threshold (completed visits) | 3 |
| Loyalty discount | 10% |

**Approach:** the official one — `mysql-connector-python` with hand-written parameterized SQL (no SQLAlchemy / Flask-Migrate).

---
## Phase 1 - Foundations

## Team Members and Ownership

| Name | Student ID | Owns |
| :--- | :--- | :--- |
| Mohamed Ashraf Taha Abdellah | 20231136 | Part of JSP |
| Mohamed Ashraf Mahmoud | 20230613 | Doctor, Appointment, Notification Services |
| Moamen Wael Saber | 20230434 | Billin Service and Part of JSP |
| Fahd Dyaa Eldin Salah Eldin | 20230287 | Part of JSP |
| Caroline Ayman Ishaaq | 20230292 | Part of Patient Service |
| Noran Mohamed Mokhtar | 20230451 | Database Schema and Sample Data and Part of Patient Service |

---

## Architecture

| Component | Technology | Port | Status |
| :--- | :--- | :--- | :--- |
| Appointment Service | Python / Flask | 5001 | Done: book, GET, cancel, complete, doctor day list (F1), reschedule (F2) |
| Doctor & Schedule Service | Python / Flask + MySQL | 5002 | Done |
| Billing Service | Python / Flask + MySQL | 5003 | Done: plans, quote, invoices, cancel invoice |
| Patient Service | Python / Flask + MySQL | 5004 | Done: register, login, profile, visits, appointments |
| Notification Service | Python / Flask + MySQL | 5005 | Done: send (CONFIRMED, CANCELLED, COMPLETED, RESCHEDULED) + list |
| Web app (UI + gateway) | Java JSP + Jakarta Servlets, Tomcat 10.x | 8080 | register, login, doctors, slots, book, confirmation, my appointments (cancel / reschedule), doctor dashboard |
| Database | MySQL 8.0, `clinic_system` | 3306 | schema + sample data |

Each service owns its tables and talks to the others only through REST/JSON. Service URLs and DB settings live in each service's `config.py` and in `webapp/.../util/ServiceConfig.java`.

---

## How to Run

### 1. Prerequisites
* MySQL 8.0+ (or XAMPP)
* Python 3.10+
* JDK 21, Maven, Apache Tomcat 10.x

### 2. Database
```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/sample_data.sql
mysql -u root -p < database/create_user.sql
```
`create_user.sql` creates `clinic_user` (change the password and keep it in sync with each service's `config.py`, or set `DB_PASSWORD`).

### 3. Python services
```bash
for s in doctor Billing Patient Appointment Notification; do pip install -r services/$s/requirements.txt; done
python services/doctor/app.py         # 5002
python services/Billing/app.py        # 5003
python services/Patient/app.py        # 5004
python services/Appointment/app.py    # 5001
python services/Notification/app.py   # 5005
```
Check each one: `GET http://localhost:<port>/health` returns `{"service": "...", "status": "UP"}`.

### 4. Web app
```bash
cd webapp
mvn clean package
```
Deploy `target/webapp.war` to Tomcat 10 and open `http://localhost:8080/webapp/login.jsp`.

### 5. Test patients
Create them through the API (so passwords are hashed) with `POST http://localhost:5004/api/patients/register`.
Create at least three: one with no insurance, one `BASIC` and one `GOLD`:
```json
{"name": "Omar Hassan", "email": "omar@test.com", "phone": "01011111111", "password": "password123"}
{"name": "Mona Ali",    "email": "mona@test.com", "phone": "01022222222", "password": "password123", "insurance_plan_code": "BASIC"}
{"name": "Sara Ahmed",  "email": "sara@test.com", "phone": "01033333333", "password": "password123", "insurance_plan_code": "GOLD"}
```
To test the loyalty discount, call `PUT http://localhost:5004/api/patients/<id>/visits` three times for one patient
(threshold for T = 9 is 3 completed visits).

### 6. Postman
Import `postman/medibook-9.postman_collection.json` (the only collection: one file, three phase folders) and run it on a **fresh database** (just after loading the three SQL files), top to bottom:
* **Phase 1** — Doctor, Billing (plans) and Patient requests, error cases included. It also creates the test patients: `1` = Sara Ahmed (GOLD), `2` = Dup User (no insurance), `3` = Omar Ali (BASIC).
* **Phase 2** — **Billing** (quote, create/duplicate invoice, errors), **Appointment** (book + GET endpoints, double booking) and **Notification** (send, list, errors).
* **Phase 3** — **Billing** (cancel invoice), **Appointment (doctor day list F1)**, **Appointment lifecycle (run in order)** (cancel, complete, reschedule, slot and invoice checks, loyalty discount reached after 3 visits), **Patient** (appointments), **Notification** (all 4 types) and **Service down (manual: stop the named service first)**.

Every request has a status-code test, so a normal run is green except the last folder. In **Service down** every request is named `[stop X] ...`: stop that service, send the requests with that prefix, then start the service again (the folder is ordered by service). Stopping Doctor, Patient or Billing must give a clean JSON `503 SERVICE_UNAVAILABLE` and leave nothing half done; stopping Notification must still give success with `"notification": "FAILED"`.

The same checks run automatically in `services/test-all-2/test_503_matrix.py` (29 checks, result in `503_test_log.md`).

---

## Phase 2 — Booking

A logged-in patient picks a slot, sees the price, and books. The **Appointment Service (5001)** is the orchestrator.

## Team Members and Ownership in Phase 2

| Name | Student ID | Owns |
| :--- | :--- | :--- |
| Mohamed Ashraf Taha Abdellah | 20231136 | Part of JSP & Billing Tests |
| Mohamed Ashraf Mahmoud | 20230613 | All Billing Service |
| Moamen Wael Saber | 20230434 | Part of JSP |
| Fahd Dyaa Eldin Salah Eldin | 20230287 | Part of JSP |
| Caroline Ayman Ishaaq | 20230292 | Appointment Service & Tests |
| Noran Mohamed Mokhtar | 20230451 | Notification Service & Tests |

### Booking flow (`POST /api/appointments/book`)
1. Validate the body (`patient_id`, `doctor_id`, `slot_id`, `reason`) → 400 on bad input.
2. Patient Service: patient exists? → 404.
3. Doctor Service: slot exists (404) and belongs to the requested doctor (400).
4. Doctor Service: `PUT /api/slots/{id}/reserve` (atomic) → 409 `SLOT_NOT_AVAILABLE` if already booked.
5. Insert the appointment as `CONFIRMED` in its own table.
6. Billing Service: `POST /api/billing/invoices`. If this fails, the slot is released, the appointment is set to `CANCELLED` and the reply is 503.
7. Notification Service: `POST /api/notifications/send` (type `CONFIRMED`). If this fails the booking still succeeds and the reply has `"notification": "FAILED"`.
8. Reply 201 with doctor, slot, invoice and notification status.

A service that is down or slower than 3 seconds gives a JSON `503 SERVICE_UNAVAILABLE`; no HTML error page is ever returned.

### Billing (`/api/billing/quote`, `/api/billing/invoices`)
`total = (fee − loyalty discount) − insurance covered + booking fee`, with the T = 9 values: booking fee **29.00 EGP**, loyalty discount 10% from **3** completed visits, insurance capped at the plan's `max_coverage`. Examples:

| Patient | Doctor | Calculation | Total |
| :--- | :--- | :--- | :--- |
| GOLD, 3+ visits | Dr. Mona Khaled (600.00) | 600 − 60 = 540; 80% = 432 (cap 500); 540 − 432 + 29 | **137.00** |
| BASIC, 0 visits | Dr. Hany Fawzy (350.00) | 50% = 175 (cap 200); 350 − 175 + 29 | **204.00** |
| No insurance | Dr. Omar Nabil (300.00) | 300 + 29 | **329.00** |

### Notification
Calls Appointment, Patient, Doctor (twice) and, for `CONFIRMED`, Billing. It prints an EMAIL and an SMS to the Notification console and inserts 2 rows into `notification_log`:
```
EMAIL TO: sara@test.com
Subject: [MediBook-9] Appointment #1 confirmed
Body: Dear Sara, your appointment with Dr. Mona Khaled is on 2026-12-27 at 10:00, room A-101. Amount due: 137.00 EGP.
SMS TO: 01033333333 | MediBook-9: Appt #1 confirmed 2026-12-27 10:00. Pay 137.00 EGP.
```

### Web app pages added in Phase 2
| Page / Servlet | What it does |
| :--- | :--- |
| `slots.jsp` | Each available slot has a **Book** button that opens `/quote` |
| `book.jsp` + `QuoteServlet` | Doctor, date, time, price breakdown (Billing `quote`) and a reason field |
| `BookServlet` (`POST /book`) | Calls Appointment `book`; on success redirects to `confirmation.jsp`, on error shows `error.jsp` with the service's message |
| `confirmation.jsp` | Appointment number, doctor, room, date, time, total to pay, notification status |

### How to check Phase 2 by hand
1. Log in, open a doctor, press **Book** on a slot, enter a reason and confirm.
2. The confirmation page shows the correct total; the Notification console shows the EMAIL and SMS.
3. In MySQL:
```sql
SELECT * FROM appointments ORDER BY appointment_id DESC LIMIT 1;
SELECT * FROM invoices ORDER BY invoice_id DESC LIMIT 1;
SELECT * FROM notification_log ORDER BY notification_id DESC LIMIT 2;
SELECT status FROM slots WHERE slot_id = <booked slot>;   -- BOOKED
```
4. Booking the same slot again returns 409 (the error page shows "Slot ... is already booked").

---

## Phase 3 — Full system

## Team Members and Ownership

| Name | Student ID | Owns |
| :--- | :--- | :--- |
| Mohamed Ashraf Taha Abdellah | 20231136 | JSP: doctor dashboard + final integration and Tests |
| Mohamed Ashraf Mahmoud | 20230613 | JSP: my appointments + error page and Tests |
| Moamen Wael Saber | 20230434 | Appointment: cancel, complete, reschedule |
| Fahd Dyaa Eldin Salah Eldin | 20230287 | Patient appointments, 503 tests |
| Caroline Ayman Ishaaq | 20230292 | Billing cancel, demo data and Tests |
| Noran Mohamed Mokhtar | 20230451 | Notification types, doctor-day endpoint and Tests |


### Cancel, complete and reschedule (Appointment Service)
All three change the appointment first and **undo it if a service they depend on is down**, so nothing is left half done. Each reply is the updated appointment plus `"notification": "SENT"` or `"FAILED"` (a notification problem never fails the action).

| Endpoint | Steps | If a service is down |
| :--- | :--- | :--- |
| `PUT /api/appointments/{id}/cancel` | status → `CANCELLED`, release slot (Doctor), cancel invoice (Billing), notify | Doctor down: appointment stays `CONFIRMED`. Billing down: slot is reserved again, appointment back to `CONFIRMED`. Both answer `503` |
| `PUT /api/appointments/{id}/complete` | status → `COMPLETED`, `+1` completed visit (Patient, this is how the loyalty discount is reached), notify | Patient down: appointment stays `CONFIRMED`, `503`, the visit is not lost |
| `PUT /api/appointments/{id}/reschedule` (F2, bonus) | `{"new_slot_id": n}`, same doctor only: reserve new slot, release old slot, update appointment, notify (the invoice does not change) | Doctor down: nothing changes, `503` |

Errors: `404 NOT_FOUND` unknown id, `409 INVALID_STATUS` if not `CONFIRMED`, `409 SLOT_NOT_AVAILABLE` (reschedule to a taken slot), `400 VALIDATION_ERROR` (missing, same, or other-doctor slot).

* `GET /api/appointments?doctor_id=1&date=2026-12-27` (F1): that day's appointments with `patient_name`, `slot_date`, `start_time` (slots come from Doctor, names from Patient; `503` if either is down).
* `GET /api/patients/{id}/appointments` (Patient Service): profile + the appointments list from the Appointment Service (`503` if it is down).
* `PUT /api/billing/invoices/{appointment_id}/cancel`: `200` with status `CANCELLED`, `409` if already cancelled, `404` if none.

### Web app pages added in Phase 3
| Page / Servlet | What it does |
| :--- | :--- |
| `myappointments.jsp` + `MyAppointmentsServlet` (`/myappointments`) | The patient's appointments (doctor, room, date, time, status) from Patient `.../appointments`; **Cancel** and **Reschedule** buttons on `CONFIRMED` ones |
| `CancelServlet` (`POST /cancel`) | Calls Appointment `cancel`; only the owner can cancel |
| `reschedule.jsp` + `RescheduleServlet` (`/reschedule`) | F2: choose another free slot of the same doctor and call Appointment `reschedule` |
| `doctor.jsp` + `DoctorDashboardServlet` (`/dashboard`) | F1: pick a doctor and a date, see that day's appointments with patient names, press **Mark completed** (Appointment `complete`) |
| `error.jsp` | Shows the service's `error.message`; "This service is temporarily unavailable, please try again" when a service is down. No stack trace is ever shown |

Helpers: `ApiClient` (HttpClient wrapper), `BaseServlet` (session check, ownership check, flash message), `Html.esc` (all values are HTML-escaped).

### How to check Phase 3 by hand
1. Log in, book two slots, open **My appointments**: both show `CONFIRMED`.
2. **Reschedule** one: it moves to the new slot and the old slot is free again. **Cancel** the other: status `CANCELLED`, slot can be booked again, invoice `CANCELLED`.
3. Open **Doctor dashboard**, choose the doctor and the date, press **Mark completed**: status `COMPLETED` and the patient's `completed_visits` goes up by 1 (after 3 visits the loyalty discount appears in the price).
4. Stop one service (for example Billing) and press **Cancel**: a friendly error is shown and the appointment is still `CONFIRMED`.

---

## Repository Layout
```
database/    schema.sql, sample_data.sql, create_user.sql
services/    doctor, Billing, Patient, Appointment, Notification
             test-all-2/ (503 test matrix script + 503_test_log.md)
webapp/      JSP / Servlet project (Maven)
postman/     medibook-9.postman_collection.json (all 3 phases, the only collection)
```