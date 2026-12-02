
package com.medibook.servlet;

import com.google.gson.JsonObject;
import com.medibook.util.ServiceConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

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

        String insurancePlanCode =
                request.getParameter("insurance_plan_code");


        // 2. Validate input data

        if (name == null || name.trim().isEmpty()) {
            writeError(response, 400,
                    "VALIDATION_ERROR", "Name is required");
            return;
        }

        if (email == null || !email.contains("@")) {
            writeError(response, 400,
                    "VALIDATION_ERROR", "Invalid email");
            return;
        }

        if (phone == null || !phone.matches("01\\d{9}")) {
            writeError(response, 400,
                    "VALIDATION_ERROR", "Invalid phone number");
            return;
        }

        if (password == null || password.length() < 6) {
            writeError(response, 400,
                    "VALIDATION_ERROR",
                    "Password must be at least 6 characters");
            return;
        }


        // 3. Create JSON object

        JsonObject patientData = new JsonObject();

        patientData.addProperty("name", name);
        patientData.addProperty("email", email);
        patientData.addProperty("phone", phone);
        patientData.addProperty("password", password);

        if (insurancePlanCode != null
                && !insurancePlanCode.trim().isEmpty()) {

            patientData.addProperty(
                    "insurance_plan_code",
                    insurancePlanCode
            );
        }


        // 4. Convert JSON object to String

        String jsonBody = patientData.toString();


        // 5. Create HTTP Client

        HttpClient client = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(3))
                .build();


        // 6. Create HTTP Request

        HttpRequest httpRequest = HttpRequest.newBuilder()
                .uri(URI.create(ServiceConfig.PATIENT_REGISTER_URL))
                .header("Content-Type", "application/json")
                .timeout(Duration.ofSeconds(3))
                .POST(HttpRequest.BodyPublishers.ofString(jsonBody))
                .build();


        // 7. Send request and handle response

        try {

            HttpResponse<String> serviceResponse =
                    client.send(
                            httpRequest,
                            HttpResponse.BodyHandlers.ofString()
                    );

            int statusCode = serviceResponse.statusCode();
            String responseBody = serviceResponse.body();

            response.setStatus(statusCode);
            response.setContentType("application/json");
            response.setCharacterEncoding("UTF-8");

            response.getWriter().write(responseBody);

        } catch (IOException e) {

            writeError(response, 503,
                    "SERVICE_UNAVAILABLE",
                    "Patient service is temporarily unavailable");

        } catch (InterruptedException e) {

            Thread.currentThread().interrupt();

            writeError(response, 503,
                    "SERVICE_UNAVAILABLE",
                    "Patient service request was interrupted");
        }
    }


    // 8. Helper method for JSON error responses

    private void writeError(HttpServletResponse response,
                            int status,
                            String code,
                            String message) throws IOException {

        response.setStatus(status);
        response.setContentType("application/json");
        response.setCharacterEncoding("UTF-8");

        JsonObject errorDetails = new JsonObject();

        errorDetails.addProperty("code", code);
        errorDetails.addProperty("message", message);

        JsonObject errorResponse = new JsonObject();

        errorResponse.add("error", errorDetails);

        response.getWriter().write(errorResponse.toString());
    }
}
