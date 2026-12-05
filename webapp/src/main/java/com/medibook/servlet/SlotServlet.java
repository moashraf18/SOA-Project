package com.medibook.servlet;

import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import java.util.Map;

import com.google.gson.Gson;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

@WebServlet("/slots")
public class SlotServlet extends HttpServlet {
    private final HttpClient client = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();
    private final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws ServletException, IOException {
        if (req.getSession(false) == null || req.getSession(false).getAttribute("patient_id") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }

        String doctorId = req.getParameter("doctor_id");
        String date = req.getParameter("date");

        if (doctorId == null || doctorId.trim().isEmpty()) {
            resp.sendRedirect(req.getContextPath() + "/doctors");
            return;
        }

        try {
            doctorId = String.valueOf(Integer.parseInt(doctorId.trim()));
        } catch (NumberFormatException e) {
            req.setAttribute("errorMessage", "Invalid doctor id.");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
            return;
        }

        try {
            String docUrl = ServiceConfig.DOCTOR_SERVICE_URL + "/api/doctors/" + doctorId;
            HttpResponse<String> docResp = client.send(
                    HttpRequest.newBuilder().uri(URI.create(docUrl)).timeout(Duration.ofSeconds(5)).GET().build(),
                    HttpResponse.BodyHandlers.ofString()
            );

            if (docResp.statusCode() != 200) {
                req.setAttribute("errorMessage", "Doctor not found.");
                req.getRequestDispatcher("/error.jsp").forward(req, resp);
                return;
            }

            String slotsUrl = ServiceConfig.DOCTOR_SERVICE_URL + "/api/doctors/" + doctorId + "/slots";
            if (date != null && !date.trim().isEmpty()) {
                slotsUrl += "?date=" + URLEncoder.encode(date.trim(), StandardCharsets.UTF_8);
            }

            HttpResponse<String> slotsResp = client.send(
                    HttpRequest.newBuilder().uri(URI.create(slotsUrl)).timeout(Duration.ofSeconds(5)).GET().build(),
                    HttpResponse.BodyHandlers.ofString()
            );

            if (slotsResp.statusCode() == 200) {
                Map doctor = gson.fromJson(docResp.body(), Map.class);
                List slots = gson.fromJson(slotsResp.body(), List.class);

                req.setAttribute("doctor", doctor);
                req.setAttribute("slots", slots);
                req.setAttribute("selectedDate", date == null ? "" : date);
                req.getRequestDispatcher("/slots.jsp").forward(req, resp);
            } else {
                req.setAttribute("errorMessage", "Invalid date format or failed to load slots.");
                req.getRequestDispatcher("/error.jsp").forward(req, resp);
            }
        } catch (Exception e) {
            req.setAttribute("errorMessage", "Doctor Service (5002) is currently unavailable.");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
        }
    }
}