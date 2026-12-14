package com.medibook.util;

public class ServiceConfig {
    public static final int T = 9;

    public static final String APPOINTMENT_SERVICE_URL  = "http://localhost:5001";
    public static final String DOCTOR_SERVICE_URL       = "http://localhost:5002";
    public static final String BILLING_SERVICE_URL      = "http://localhost:5003";
    public static final String PATIENT_SERVICE_URL      = "http://localhost:5004";
    public static final String NOTIFICATION_SERVICE_URL = "http://localhost:5005";

    public static final String APPOINTMENT_BOOK_URL = APPOINTMENT_SERVICE_URL + "/api/appointments/book";
    public static final String PATIENT_REGISTER_URL = PATIENT_SERVICE_URL + "/api/patients/register";
    public static final String PATIENT_LOGIN_URL    = PATIENT_SERVICE_URL + "/api/patients/login";
}