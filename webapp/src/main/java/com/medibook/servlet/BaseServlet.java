package com.medibook.servlet;

import java.io.IOException;
import java.util.Map;

import com.medibook.util.ApiClient;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

/** Shared helpers for the servlets added in Phase 3. */
public abstract class BaseServlet extends HttpServlet {

    /**
     * Returns the logged-in patient's id, or redirects to login.jsp and returns null
     * when there is no session.
     */
    protected Integer requirePatient(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return null;
        }
        return (Integer) session.getAttribute("patient_id");
    }

    protected void showError(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }

    /** One-time success message shown on the next page (Post/Redirect/Get). */
    protected void flash(HttpServletRequest req, String message) {
        req.getSession().setAttribute("flash", message);
    }

    /** Parses a positive integer parameter; returns null when it is missing or invalid. */
    protected static Integer positiveInt(String value) {
        try {
            int n = Integer.parseInt(String.valueOf(value).trim());
            return n > 0 ? n : null;
        } catch (NumberFormatException e) {
            return null;
        }
    }

    /**
     * Loads appointment "appointment_id" from the Appointment Service and checks that it
     * belongs to the logged-in patient. On any problem it shows error.jsp and returns null.
     */
    protected Map<?, ?> loadOwnedAppointment(HttpServletRequest req, HttpServletResponse resp, int patientId)
            throws ServletException, IOException {
        Integer appointmentId = positiveInt(req.getParameter("appointment_id"));
        if (appointmentId == null) {
            showError(req, resp, "Invalid appointment number.");
            return null;
        }
        ApiClient.Result r;
        try {
            r = ApiClient.get(ServiceConfig.APPOINTMENT_SERVICE_URL + "/api/appointments/" + appointmentId);
        } catch (IOException e) {
            showError(req, resp, ApiClient.UNAVAILABLE);
            return null;
        }
        if (!r.isOk()) {
            showError(req, resp, r.errorMessage());
            return null;
        }
        Object json = r.json();
        if (!(json instanceof Map)) {
            showError(req, resp, "The Appointment Service sent an unreadable reply.");
            return null;
        }
        Map<?, ?> appointment = (Map<?, ?>) json;
        Object owner = appointment.get("patient_id");
        if (!(owner instanceof Number) || ((Number) owner).intValue() != patientId) {
            showError(req, resp, "This appointment does not belong to you.");
            return null;
        }
        return appointment;
    }
}
