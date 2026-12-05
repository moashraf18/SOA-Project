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
| Appointment Service | Python / Flask | 5001 | `/health` (booking flow in Phase 2) |
| Doctor & Schedule Service | Python / Flask + MySQL | 5002 | Phase 1 done |
| Billing Service | Python / Flask + MySQL | 5003 | Insurance plans (quote + invoices in Phase 2) |
| Patient Service | Python / Flask + MySQL | 5004 | Phase 1 done |
| Notification Service | Python / Flask + MySQL | 5005 | `/health` (Phase 2) |
| Web app (UI + gateway) | Java JSP + Jakarta Servlets, Tomcat 10.x | 8080 | register, login, doctors, slots |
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
Create them through the API (so passwords are hashed). Example bodies are in `services/Patient/patients.json`
(one with no insurance, one `BASIC`, one `GOLD`):
```bash
POST http://localhost:5004/api/patients/register
```

### 6. Postman
Import `postman/medibook-9.postman_collection.json`. Requests include error cases and basic tests.
Run the Doctor and Patient folders against a fresh database.

---

## Repository Layout
```
database/    schema.sql, sample_data.sql, create_user.sql
services/    doctor, Billing, Patient, Appointment, Notification
webapp/      JSP / Servlet project (Maven)
postman/     medibook-9.postman_collection.json
```