
DOCTORS = [
    {"doctor_id": 1, "name": "Dr. Mona Khaled", "specialty": "Cardiology", "consultation_fee": 600.00, "room": "A-101"},
    {"doctor_id": 2, "name": "Dr. Hany Fawzy", "specialty": "ENT", "consultation_fee": 350.00, "room": "A-102"},
    {"doctor_id": 3, "name": "Dr. Salma Adel", "specialty": "Dermatology", "consultation_fee": 400.00, "room": "B-201"},
    {"doctor_id": 4, "name": "Dr. Omar Nabil", "specialty": "Pediatrics", "consultation_fee": 300.00, "room": "B-202"},
    {"doctor_id": 5, "name": "Dr. Laila Samir", "specialty": "Dentistry", "consultation_fee": 250.00, "room": "C-301"},
]

_TIMES = [("2026-12-27", "10:00"), ("2026-12-27", "10:30"),
          ("2026-12-28", "11:00"), ("2026-12-28", "11:30")]

SLOTS = []
for _d in DOCTORS:
    for _date, _time in _TIMES:
        SLOTS.append({
            "slot_id": len(SLOTS) + 1,
            "doctor_id": _d["doctor_id"],
            "slot_date": _date,      
            "start_time": _time,     
            "status": "AVAILABLE",
        })
