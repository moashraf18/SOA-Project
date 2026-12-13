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
            showError(req, resp, "Doctor ID.");
            return;
        }
        if(slotIdStr == null || slotIdStr.trim().isEmpty()) {
            showError(req, resp, "Slot ID.");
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
            // TODO 3: GET the doctor from ServiceConfig.DOCTOR_SERVICE_URL
            //   + "/api/doctors/" + doctorId
            //   - Build the HttpRequest, send it with client.send(...)
            //   - If status != 200: showError(req, resp, "Doctor not found.") and return
            //   - Parse the body: Map doctor = gson.fromJson(body, Map.class);
            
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
            

            // TODO 4: GET the slot from ServiceConfig.DOCTOR_SERVICE_URL
            //   + "/api/slots/" + slotId
            //   - If status != 200: "Slot not found."
            //   - Check the slot's "doctor_id" matches the requested doctor
            //     (careful: Gson gives numbers as Double)
            //   - Check slot "status" is "AVAILABLE", otherwise showError
            //     ("This slot is no longer available.")

            String slotUrl = ServiceConfig.DOCTOR_SERVICE_URL + "/api/slots/" + slotId;
            HttpResponse<String> slotResp = client.send(
                    HttpRequest.newBuilder().uri(URI.create(slotUrl)).timeout(Duration.ofSeconds(5)).GET().build(),
                    HttpResponse.BodyHandlers.ofString()
            );

            if(slotResp.statusCode() == 200) {
                Map slot = gson.fromJson(slotResp.body(), Map.class);
                int slotDoctorId = (int) slot.get("doctor_id");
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


            // TODO 5: POST to ServiceConfig.BILLING_SERVICE_URL + "/api/billing/quote"
            //   - Body JSON: {"patient_id": <from session>, "doctor_id": <doctorId>}
            //     (build it with a Map and gson.toJson, so the numbers stay numbers)
            //   - Use .header("Content-Type", "application/json")
            //     and .POST(HttpRequest.BodyPublishers.ofString(json))
            //   - Status 200 -> parse into Map quote
            //   - Status 404 -> showError("Patient or doctor not found.")
            //   - anything else -> showError("Billing service returned an error.")

            // TODO 6: Put doctor, slot and quote into request attributes
            //   (req.setAttribute) and forward to /book.jsp

        } catch (Exception e) {
            // TODO 7: Billing or Doctor service is down (connection refused,
            //   timeout...). Show a friendly "service unavailable" message.\
            return;
            
        }
    }

    // Provided helper: forwards to error.jsp with a message.
    private void showError(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}