package com.medibook.servlet;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

@WebServlet("/register")
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest request,
                          HttpServletResponse response)
            throws ServletException, IOException {

        // 1. Read request parameters
        request.setCharacterEncoding("UTF-8");

        String name = request.getParameter("name");
        String email = request.getParameter("email");
        String phone = request.getParameter("phone");
        String password = request.getParameter("password");
        String insurancePlanCode = request.getParameter("insurance_plan_code");

        // 2. Validate input data
        if (name == null || name.trim().isEmpty()) {
            forwardError(request, response, "Name is required");
            return;
        }

        if (email == null || !email.contains("@")) {
            forwardError(request, response, "Invalid email");
            return;
        }

        if (phone == null || !phone.matches("01\\d{9}")) {
            forwardError(request, response, "Invalid phone number (must be 11 digits starting with 01)");
            return;
        }

        if (password == null || password.length() < 6) {
            forwardError(request, response, "Password must be at least 6 characters");
            return;
        }

        // 3. Create JSON object
        JsonObject patientData = new JsonObject();
        patientData.addProperty("name", name.trim());
        patientData.addProperty("email", email.trim());
        patientData.addProperty("phone", phone.trim());
        patientData.addProperty("password", password);

        if (insurancePlanCode != null && !insurancePlanCode.trim().isEmpty()) {
            patientData.addProperty("insurance_plan_code", insurancePlanCode.trim().toUpperCase());
        }

        // 4. Create HTTP Client & Request
        HttpClient client = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(3))
                .build();

        HttpRequest httpRequest = HttpRequest.newBuilder()
                .uri(URI.create(ServiceConfig.PATIENT_REGISTER_URL))
                .header("Content-Type", "application/json")
                .timeout(Duration.ofSeconds(5))
                .POST(HttpRequest.BodyPublishers.ofString(patientData.toString()))
                .build();

        // 5. Send request and handle response
        try {
            HttpResponse<String> serviceResponse =
                    client.send(httpRequest, HttpResponse.BodyHandlers.ofString());

            int statusCode = serviceResponse.statusCode();
            String responseBody = serviceResponse.body();

            if (statusCode == 201) {
                // Success: redirect to login page
                response.sendRedirect(request.getContextPath() + "/login.jsp?registered=1");
            } else {
                // Extract error message from Python JSON response
                String errorMsg = "Registration failed.";
                try {
                    JsonObject json = JsonParser.parseString(responseBody).getAsJsonObject();
                    if (json.has("error")) {
                        errorMsg = json.getAsJsonObject("error").get("message").getAsString();
                    }
                } catch (Exception ignored) {}

                forwardError(request, response, errorMsg);
            }

        } catch (IOException e) {
            forwardError(request, response, "Patient service (5004) is temporarily unavailable.");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            forwardError(request, response, "Patient service request was interrupted.");
        }
    }

    // Helper method to show error inside register.jsp
    private void forwardError(HttpServletRequest request,
                              HttpServletResponse response,
                              String message) throws ServletException, IOException {
        request.setAttribute("error", message);
        request.getRequestDispatcher("/register.jsp").forward(request, response);
    }
}