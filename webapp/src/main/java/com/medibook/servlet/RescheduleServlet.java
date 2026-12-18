package com.medibook.servlet;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonObject;
import com.medibook.util.ApiClient;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/**
 * F2 (bonus): moves a CONFIRMED appointment to another free slot of the same doctor.
 * GET shows the free slots, POST calls PUT /api/appointments/{id}/reschedule.
 */
@WebServlet("/reschedule")
public class RescheduleServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        Integer patientId = requirePatient(req, resp);
        if (patientId == null) return;

        Map<?, ?> appointment = loadOwnedAppointment(req, resp, patientId);
        if (appointment == null) return;

        if (!"CONFIRMED".equals(String.valueOf(appointment.get("status")))) {
            showError(req, resp, "Only CONFIRMED appointments can be rescheduled.");
            return;
        }

        int doctorId = ((Number) appointment.get("doctor_id")).intValue();
        int currentSlotId = ((Number) appointment.get("slot_id")).intValue();

        try {
            ApiClient.Result doctor = ApiClient.get(ServiceConfig.DOCTOR_SERVICE_URL + "/api/doctors/" + doctorId);
            if (!doctor.isOk()) {
                showError(req, resp, doctor.errorMessage());
                return;
            }
            ApiClient.Result slots = ApiClient.get(
                    ServiceConfig.DOCTOR_SERVICE_URL + "/api/doctors/" + doctorId + "/slots");
            if (!slots.isOk()) {
                showError(req, resp, slots.errorMessage());
                return;
            }
            ApiClient.Result current = ApiClient.get(ServiceConfig.DOCTOR_SERVICE_URL + "/api/slots/" + currentSlotId);

            List<Object> freeSlots = new ArrayList<>();
            if (slots.json() instanceof List) {
                for (Object o : (List<?>) slots.json()) {
                    if (o instanceof Map && ((Number) ((Map<?, ?>) o).get("slot_id")).intValue() != currentSlotId) {
                        freeSlots.add(o);
                    }
                }
            }

            req.setAttribute("appointment", appointment);
            req.setAttribute("doctor", doctor.json());
            req.setAttribute("currentSlot", current.isOk() ? current.json() : null);
            req.setAttribute("slots", freeSlots);
        } catch (IOException e) {
            showError(req, resp, ApiClient.UNAVAILABLE);
            return;
        }

        req.getRequestDispatcher("/reschedule.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        Integer patientId = requirePatient(req, resp);
        if (patientId == null) return;

        Map<?, ?> appointment = loadOwnedAppointment(req, resp, patientId);
        if (appointment == null) return;

        Integer newSlotId = positiveInt(req.getParameter("new_slot_id"));
        if (newSlotId == null) {
            showError(req, resp, "Please choose a new slot.");
            return;
        }

        int appointmentId = ((Number) appointment.get("appointment_id")).intValue();
        JsonObject body = new JsonObject();
        body.addProperty("new_slot_id", newSlotId);

        ApiClient.Result r;
        try {
            r = ApiClient.put(ServiceConfig.APPOINTMENT_SERVICE_URL
                    + "/api/appointments/" + appointmentId + "/reschedule", body);
        } catch (IOException e) {
            showError(req, resp, ApiClient.UNAVAILABLE);
            return;
        }

        if (!r.isOk()) {
            showError(req, resp, r.errorMessage());
            return;
        }

        flash(req, "Appointment #" + appointmentId + " was moved to the new slot.");
        resp.sendRedirect(req.getContextPath() + "/myappointments");
    }
}
