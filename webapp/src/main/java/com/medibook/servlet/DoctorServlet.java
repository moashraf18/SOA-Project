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

import com.google.gson.Gson;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {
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

        String specialty = req.getParameter("specialty");
        String url = ServiceConfig.DOCTOR_SERVICE_URL + "/api/doctors";

        if (specialty != null && !specialty.trim().isEmpty()) {
            url += "?specialty=" + URLEncoder.encode(specialty.trim(), StandardCharsets.UTF_8);
        }

        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(url))
                    .timeout(Duration.ofSeconds(5))
                    .GET()
                    .build();

            HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());

            if (response.statusCode() == 200) {
                List doctors = gson.fromJson(response.body(), List.class);
                req.setAttribute("doctors", doctors);
                req.setAttribute("selectedSpecialty", specialty == null ? "" : specialty);
                req.getRequestDispatcher("/index.jsp").forward(req, resp);
            } else {
                req.setAttribute("errorMessage", "Unable to load doctors (Status: " + response.statusCode() + ")");
                req.getRequestDispatcher("/error.jsp").forward(req, resp);
            }
        } catch (Exception e) {
            req.setAttribute("errorMessage", "Doctor Service (5002) is currently unavailable. Please make sure it is running.");
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
        }
    }
}