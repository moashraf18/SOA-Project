# MediBook — Clinic Appointment & Billing System (SOA Project - Phase 1)

**Team ID:** 9 (`T = 9`)  
**Course:** Service-Oriented Architecture (SOA)  
**Faculty of Computers and Artificial Intelligence — Cairo University**

---

## Team Members

| Name | Student ID
| :--- | :--- | :--- |
| Mohamed Ashraf Taha Abdellah | 20231136 |
| Mohamed Ashraf Mahmoud | 20230613 |
| Moamen Wael Saber | 20230434 |
| Fahd Dyaa Eldin Salah Eldin | 20230287 |
| Caroline Ayman Ishaaq | 20230292 |
| Noran Mohamed Mokhtar | 20230451 |

---

## System Architecture & Services

| Component | Technology | Port | Status (Phase 1) |
| :--- | :--- | :--- | :--- |
| **Appointment Service** | Python (Flask) | `5001` | Health Check Ready (`Phase 2` Orchestrator) |
| **Doctor & Schedule Service** | Python (Flask) | `5002` | Implemented & Tested |
| **Billing & Insurance Service** | Python (Flask) | `5003` | Implemented (Insurance Plans Lookup) |
| **Patient Service** | Python (Flask) | `5004` | Implemented & Tested |
| **Notification Service** | Python (Flask) | `5005` | Health Check Ready (`Phase 2`) |
| **Web Application (Client UI)** | Java 21 (JSP & Servlets / Tomcat 10) | `8080` | Implemented & Tested |
| **Database** | MySQL (`clinic_system`) | `3306` | Schema & Sample Data Loaded |

---

## Prerequisites

* **MySQL Server** (via XAMPP or standalone MySQL 8.0+)
* **Python 3.10+** with required packages:
  ```bash
  pip install flask mysql-connector-python requests werkzeug
