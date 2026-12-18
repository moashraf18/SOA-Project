package com.medibook.servlet;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.List;
import java.util.Map;

import com.medibook.util.ApiClient;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/**
 * F1 doctor dashboard: pick a doctor and a date, list that day's appointments
 * (Appointment Service GET /api/appointments?doctor_id=&date=) and mark them completed.
 */
@WebServlet("/dashboard")
public class DoctorDashboardServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        if (requirePatient(req, resp) == null) return;

        try {
            ApiClient.Result doctors = ApiClient.get(ServiceConfig.DOCTOR_SERVICE_URL + "/api/doctors");
            if (!doctors.isOk() || !(doctors.json() instanceof List)) {
                showError(req, resp, doctors.isOk() ? "Unable to read the doctors list." : doctors.errorMessage());
                return;
            }
            req.setAttribute("doctors", doctors.json());

            String doctorParam = req.getParameter("doctor_id");
            String dateParam = req.getParameter("date");
            boolean searched = doctorParam != null && !doctorParam.isBlank()
                    && dateParam != null && !dateParam.isBlank();

            if (searched) {
                Integer doctorId = positiveInt(doctorParam);
                if (doctorId == null) {
                    showError(req, resp, "Invalid doctor.");
                    return;
                }
                String date;
                try {
                    date = LocalDate.parse(dateParam.trim()).toString();
                } catch (DateTimeParseException e) {
                    showError(req, resp, "Invalid date. Use the format YYYY-MM-DD.");
                    return;
                }

                ApiClient.Result day = ApiClient.get(ServiceConfig.APPOINTMENT_SERVICE_URL
                        + "/api/appointments?doctor_id=" + doctorId
                        + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8));
                if (!day.isOk()) {
                    showError(req, resp, day.errorMessage());
                    return;
                }
                req.setAttribute("dayAppointments", day.json() instanceof List ? day.json() : List.of());
                req.setAttribute("selectedDoctorId", doctorId);
                req.setAttribute("selectedDate", date);
            }
        } catch (IOException e) {
            showError(req, resp, ApiClient.UNAVAILABLE);
            return;
        }

        HttpSessionFlash.moveToRequest(req);
        req.getRequestDispatcher("/doctor.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        if (requirePatient(req, resp) == null) return;

        Integer appointmentId = positiveInt(req.getParameter("appointment_id"));
        Integer doctorId = positiveInt(req.getParameter("doctor_id"));
        String date = req.getParameter("date");
        if (appointmentId == null || doctorId == null || date == null) {
            showError(req, resp, "Invalid appointment, doctor or date.");
            return;
        }

        ApiClient.Result r;
        try {
            r = ApiClient.put(ServiceConfig.APPOINTMENT_SERVICE_URL
                    + "/api/appointments/" + appointmentId + "/complete", null);
        } catch (IOException e) {
            showError(req, resp, ApiClient.UNAVAILABLE);
            return;
        }

        if (!r.isOk()) {
            showError(req, resp, r.errorMessage());
            return;
        }

        flash(req, "Appointment #" + appointmentId + " marked as completed.");
        resp.sendRedirect(req.getContextPath() + "/dashboard?doctor_id=" + doctorId
                + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8));
    }
}
