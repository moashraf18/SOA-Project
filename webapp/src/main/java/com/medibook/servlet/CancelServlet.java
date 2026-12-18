package com.medibook.servlet;

import java.io.IOException;
import java.util.Map;

import com.medibook.util.ApiClient;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/** Cancels a CONFIRMED appointment through the Appointment Service. */
@WebServlet("/cancel")
public class CancelServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/myappointments");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        Integer patientId = requirePatient(req, resp);
        if (patientId == null) return;

        Map<?, ?> appointment = loadOwnedAppointment(req, resp, patientId);
        if (appointment == null) return;

        int appointmentId = ((Number) appointment.get("appointment_id")).intValue();

        ApiClient.Result r;
        try {
            r = ApiClient.put(ServiceConfig.APPOINTMENT_SERVICE_URL
                    + "/api/appointments/" + appointmentId + "/cancel", null);
        } catch (IOException e) {
            showError(req, resp, ApiClient.UNAVAILABLE);
            return;
        }

        if (!r.isOk()) {
            showError(req, resp, r.errorMessage());
            return;
        }

        flash(req, "Appointment #" + appointmentId + " was cancelled. The slot is free again.");
        resp.sendRedirect(req.getContextPath() + "/myappointments");
    }
}
