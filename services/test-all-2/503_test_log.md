# 503 test log

Run on 2026-12-18 01:59. 29 of 29 checks passed.

| Service stopped | Check | Expected | Got | Result |
|---|---|---|---|---|
| Doctor | Appointment: book | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Doctor | Appointment: cancel | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Doctor | appointment still CONFIRMED after failed cancel | CONFIRMED | CONFIRMED | PASS |
| Doctor | Appointment: reschedule | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Doctor | appointment still CONFIRMED after failed reschedule | CONFIRMED | CONFIRMED | PASS |
| Doctor | Appointment: doctor day list (F1) | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Doctor | Billing: quote | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Doctor | Billing: create invoice | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Doctor | Notification: send | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Patient | Appointment: book | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Patient | slot untouched after failed book | AVAILABLE | AVAILABLE | PASS |
| Patient | Appointment: complete | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Patient | appointment still CONFIRMED (visit not lost) | CONFIRMED | CONFIRMED | PASS |
| Patient | Appointment: doctor day list (F1, needs patient names) | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Patient | Billing: quote | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Patient | Notification: send | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Billing | Patient: register with insurance plan | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Billing | Appointment: book | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Billing | slot released again (compensation) | AVAILABLE | AVAILABLE | PASS |
| Billing | Appointment: cancel | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Billing | appointment back to CONFIRMED | CONFIRMED | CONFIRMED | PASS |
| Billing | slot back to BOOKED | BOOKED | BOOKED | PASS |
| Billing | Notification: send CONFIRMED (needs the invoice) | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Appointment | Patient: GET appointments | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Appointment | Notification: send | 503 SERVICE_UNAVAILABLE (JSON) | 503 SERVICE_UNAVAILABLE | PASS |
| Notification | Appointment: book still succeeds | 201 + notification FAILED | 201 FAILED | PASS |
| Notification | Appointment: cancel still succeeds | 200 + notification FAILED | 200 FAILED | PASS |
| Notification | Appointment: complete still succeeds | 200 + notification FAILED | 200 FAILED | PASS |
| Notification | Appointment: reschedule still succeeds | 200 + notification FAILED | 200 FAILED | PASS |
