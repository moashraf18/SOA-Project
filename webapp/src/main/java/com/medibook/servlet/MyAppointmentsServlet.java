package com.medibook.servlet;

import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.medibook.util.ApiClient;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/**
 * Shows the logged-in patient's appointments. The list comes from the Patient Service
 * (GET /api/patients/{id}/appointments); doctor name, room, date and time are added
 * from the Doctor & Schedule Service.
 */
@WebServlet("/myappointments")
public class MyAppointmentsServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        Integer patientId = requirePatient(req, resp);
        if (patientId == null) return;

        ApiClient.Result r;
        try {
            r = ApiClient.get(ServiceConfig.PATIENT_SERVICE_URL + "/api/patients/" + patientId + "/appointments");
        } catch (IOException e) {
            showError(req, resp, ApiClient.UNAVAILABLE);
            return;
        }
        if (!r.isOk()) {
            showError(req, resp, r.errorMessage());
            return;
        }

        Object json = r.json();
        List<?> appointments = List.of();
        if (json instanceof Map && ((Map<?, ?>) json).get("appointments") instanceof List) {
            appointments = (List<?>) ((Map<?, ?>) json).get("appointments");
        }

        Map<Integer, Map<?, ?>> doctorCache = new HashMap<>();
        Map<Integer, Map<?, ?>> slotCache = new HashMap<>();
        List<Map<String, Object>> rows = new ArrayList<>();

        for (Object o : appointments) {
            if (!(o instanceof Map)) continue;
            Map<?, ?> a = (Map<?, ?>) o;
            int doctorId = ((Number) a.get("doctor_id")).intValue();
            int slotId = ((Number) a.get("slot_id")).intValue();

            Map<?, ?> doctor = lookup(doctorCache, doctorId, "/api/doctors/");
            Map<?, ?> slot = lookup(slotCache, slotId, "/api/slots/");

            Map<String, Object> row = new LinkedHashMap<>();
            row.put("appointment_id", ((Number) a.get("appointment_id")).intValue());
            row.put("status", String.valueOf(a.get("status")));
            row.put("reason", a.get("reason") == null ? "" : String.valueOf(a.get("reason")));
            row.put("doctor_name", doctor != null ? String.valueOf(doctor.get("name")) : "Doctor #" + doctorId);
            row.put("room", doctor != null ? String.valueOf(doctor.get("room")) : "-");
            row.put("slot_date", slot != null ? String.valueOf(slot.get("slot_date")) : "-");
            row.put("start_time", slot != null ? String.valueOf(slot.get("start_time")) : "-");
            rows.add(row);
        }

        HttpSessionFlash.moveToRequest(req);
        req.setAttribute("appointments", rows);
        req.getRequestDispatcher("/myappointments.jsp").forward(req, resp);
    }

    /** Doctor / slot lookup with a small cache; returns null if the Doctor Service cannot answer. */
    private Map<?, ?> lookup(Map<Integer, Map<?, ?>> cache, int id, String path) {
        if (cache.containsKey(id)) return cache.get(id);
        Map<?, ?> result = null;
        try {
            ApiClient.Result r = ApiClient.get(ServiceConfig.DOCTOR_SERVICE_URL + path + id);
            if (r.isOk() && r.json() instanceof Map) {
                result = (Map<?, ?>) r.json();
            }
        } catch (IOException ignored) {
            // the page still works, it just shows ids instead of names
        }
        cache.put(id, result);
        return result;
    }
}
