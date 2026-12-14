package com.medibook.servlet;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Map;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

/**
 * Receives the booking form from book.jsp, calls the Appointment Service
 * (POST /api/appointments/book) and sends the patient to confirmation.jsp.
 */
@WebServlet("/book")
public class BookServlet extends HttpServlet {

    private static final String UNAVAILABLE =
            "This service is temporarily unavailable, please try again";

    private final HttpClient client = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();
    private final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/doctors");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        req.setCharacterEncoding("UTF-8");

        HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }
        int patientId = (Integer) session.getAttribute("patient_id");

        int doctorId;
        int slotId;
        try {
            doctorId = Integer.parseInt(String.valueOf(req.getParameter("doctor_id")).trim());
            slotId = Integer.parseInt(String.valueOf(req.getParameter("slot_id")).trim());
        } catch (NumberFormatException e) {
            showError(req, resp, "Invalid doctor or slot.");
            return;
        }
        if (doctorId <= 0 || slotId <= 0) {
            showError(req, resp, "Invalid doctor or slot.");
            return;
        }

        String reason = req.getParameter("reason");
        reason = reason == null ? "" : reason.trim();
        if (reason.isEmpty()) {
            showError(req, resp, "Please enter a reason for the visit.");
            return;
        }
        if (reason.length() > 255) {
            showError(req, resp, "The reason must be at most 255 characters.");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("patient_id", patientId);
        body.addProperty("doctor_id", doctorId);
        body.addProperty("slot_id", slotId);
        body.addProperty("reason", reason);

        HttpResponse<String> apiResponse;
        try {
            HttpRequest apiRequest = HttpRequest.newBuilder()
                    .uri(URI.create(ServiceConfig.APPOINTMENT_BOOK_URL))
                    .header("Content-Type", "application/json")
                    .header("Accept", "application/json")
                    .timeout(Duration.ofSeconds(20))
                    .POST(HttpRequest.BodyPublishers.ofString(body.toString()))
                    .build();
            apiResponse = client.send(apiRequest, HttpResponse.BodyHandlers.ofString());
        } catch (IOException e) {
            showError(req, resp, UNAVAILABLE);
            return;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            showError(req, resp, "The booking request was interrupted. Please try again.");
            return;
        }

        if (apiResponse.statusCode() == 201) {
            Map<?, ?> booking;
            try {
                booking = gson.fromJson(apiResponse.body(), Map.class);
            } catch (RuntimeException e) {
                booking = null;
            }
            if (booking == null || booking.get("appointment_id") == null) {
                showError(req, resp, "The booking was saved but the reply could not be read. "
                        + "Please check your appointments.");
                return;
            }
            // Post/Redirect/Get: a page refresh must not send the booking again.
            session.setAttribute("lastBooking", booking);
            resp.sendRedirect(req.getContextPath() + "/confirmation.jsp");
            return;
        }

        showError(req, resp, serviceMessage(apiResponse));
    }

    /** Takes error.message from the service's JSON error body. */
    private String serviceMessage(HttpResponse<String> response) {
        try {
            JsonElement element = JsonParser.parseString(response.body());
            if (element.isJsonObject() && element.getAsJsonObject().has("error")) {
                JsonElement error = element.getAsJsonObject().get("error");
                if (error.isJsonObject() && error.getAsJsonObject().has("message")
                        && !error.getAsJsonObject().get("message").isJsonNull()) {
                    return error.getAsJsonObject().get("message").getAsString();
                }
            }
        } catch (RuntimeException ignored) {
            // fall through to the generic message
        }
        return response.statusCode() >= 500
                ? UNAVAILABLE
                : "The booking could not be completed (error " + response.statusCode() + ").";
    }

    private void showError(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("errorMessage", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
