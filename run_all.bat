@echo off
start "Appointment 5001" cmd /k "C:\Users\TOP_ON1E\anaconda3\python.exe services\Appointment\app.py"
start "Doctor 5002" cmd /k "C:\Users\TOP_ON1E\anaconda3\python.exe services\doctor\app.py"
start "Billing 5003" cmd /k "C:\Users\TOP_ON1E\anaconda3\python.exe services\Billing\app.py"
start "Patient 5004" cmd /k "C:\Users\TOP_ON1E\anaconda3\python.exe services\Patient\app.py"
start "Notification 5005" cmd /k "C:\Users\TOP_ON1E\anaconda3\python.exe services\Notification\app.py"