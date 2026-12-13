package com.medibook.servlet;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Map;

import com.google.gson.Gson;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

@WebServlet("/quote")
public class QuoteServlet extends HttpServlet {

    private final HttpClient client = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();
    private final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        if (req.getSession(false) == null || req.getSession(false).getAttribute("patient_id") == null){
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }


        String doctorIdStr = req.getParameter("doctor_id");
        String slotIdStr = req.getParameter("slot_id");
        int doctorId, slotId;

        if(doctorIdStr == null || doctorIdStr.trim().isEmpty()) {
            showError(req, resp, "Doctor ID is required.");
            return;
        }
        if(slotIdStr == null || slotIdStr.trim().isEmpty()) {
            showError(req, resp, "Slot ID is required.");
            return;
        }

        try {
            doctorId = Integer.parseInt(doctorIdStr.trim());
        } catch (NumberFormatException e) {
            showError(req, resp, "Invalid doctor id.");
            return;
        }

        try {
            slotId = Integer.parseInt(slotIdStr.trim());
        } catch (NumberFormatException e) {
            showError(req, resp, "Invalid slot id.");
            return;
        }


        try {

            String docUrl = ServiceConfig.DOCTOR_SERVICE_URL + "/api/doctors/" + doctorId;
            HttpResponse<String> docResp = client.send(
                    HttpRequest.newBuilder().uri(URI.create(docUrl)).timeout(Duration.ofSeconds(5)).GET().build(),
                    HttpResponse.BodyHandlers.ofString()
            );

            if(docResp.statusCode() == 200) {
                Map doctor = gson.fromJson(docResp.body(), Map.class);
                req.setAttribute("doctor", doctor);
            } else {
                req.setAttribute("errorMessage", "Doctor not found.");
                req.getRequestDispatcher("/error.jsp").forward(req, resp);
                return;
            }
            
            String slotUrl = ServiceConfig.DOCTOR_SERVICE_URL + "/api/slots/" + slotId;
            HttpResponse<String> slotResp = client.send(
                    HttpRequest.newBuilder().uri(URI.create(slotUrl)).timeout(Duration.ofSeconds(5)).GET().build(),
                    HttpResponse.BodyHandlers.ofString()
            );

            if(slotResp.statusCode() == 200) {
                Map slot = gson.fromJson(slotResp.body(), Map.class);
                int slotDoctorId = ((Number) slot.get("doctor_id")).intValue();
                String slotStatus = (String) slot.get("status");

                if (slotDoctorId != doctorId) {
                    showError(req, resp, "Slot does not belong to the requested doctor.");
                    return;
                }

                if (!"AVAILABLE".equals(slotStatus)) {
                    showError(req, resp, "This slot is no longer available.");
                    return;
                }

                req.setAttribute("slot", slot);
            } else {
                showError(req, resp, "Slot not found.");
                return;
            }

            Integer patientId = (Integer) req.getSession(false).getAttribute("patient_id");
            Map<String, Object> quoteBody = Map.of(
                    "patient_id", patientId,
                    "doctor_id", doctorId
            );
            String json = gson.toJson(quoteBody);

            String quoteUrl = ServiceConfig.BILLING_SERVICE_URL + "/api/billing/quote";
            HttpResponse<String> quoteResp = client.send(
                    HttpRequest.newBuilder().uri(URI.create(quoteUrl)).timeout(Duration.ofSeconds(5))
                            .header("Content-Type", "application/json").POST(HttpRequest.BodyPublishers.ofString(json))
                            .build(),
                    HttpResponse.BodyHandlers.ofString()
            );

            if (quoteResp.statusCode() == 200) {
                Map quote = gson.fromJson(quoteResp.body(), Map.class);
                req.setAttribute("quote", quote);
            }
            else if (quoteResp.statusCode() == 404) {
                showError(req, resp, "Patient or doctor not found.");
                return;
            } 
            else {
                showError(req, resp, "Billing service returned an error.");
                return;
            }
            req.getRequestDispatcher("/book.jsp").forward(req, resp);

        } catch (Exception e) {
             showError(req, resp, "A service is temporarily unavailable. Please try again later.");
        }
    }

    private void showError(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}