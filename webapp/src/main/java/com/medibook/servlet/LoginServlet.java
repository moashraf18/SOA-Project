
package com.medibook.servlet;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import com.medibook.util.ServiceConfig;

@WebServlet("/login")
public class LoginServlet extends HttpServlet {

    @Override
    protected void doPost(HttpServletRequest request,
                          HttpServletResponse response)
            throws ServletException, IOException {

        request.setCharacterEncoding("UTF-8");

        String email = request.getParameter("email");
        String password = request.getParameter("password");

        if (email == null || !email.contains("@")
                || password == null || password.isEmpty()) {

            request.setAttribute(
                    "errorMessage",
                    "Please enter a valid email and password"
            );

            request.getRequestDispatcher("/login.jsp")
                    .forward(request, response);

            return;
        }

        JsonObject loginData = new JsonObject();

        loginData.addProperty("email", email);
        loginData.addProperty("password", password);

        String jsonBody = loginData.toString();

        HttpClient client = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(3))
                .build();

        HttpRequest httpRequest = HttpRequest.newBuilder()
                .uri(URI.create(ServiceConfig.PATIENT_LOGIN_URL))
                .header("Content-Type", "application/json")
                .header("Accept", "application/json")
                .timeout(Duration.ofSeconds(3))
                .POST(HttpRequest.BodyPublishers.ofString(jsonBody))
                .build();

        HttpResponse<String> apiResponse;

        try {

            apiResponse = client.send(
                    httpRequest,
                    HttpResponse.BodyHandlers.ofString()
            );

        } catch (IOException e) {

            request.setAttribute(
                    "errorMessage",
                    "This service is temporarily unavailable, please try again"
            );

            request.getRequestDispatcher("/login.jsp")
                    .forward(request, response);

            return;

        } catch (InterruptedException e) {

            Thread.currentThread().interrupt();

            request.setAttribute(
                    "errorMessage",
                    "The login request was interrupted. Please try again."
            );

            request.getRequestDispatcher("/login.jsp")
                    .forward(request, response);

            return;
        }

        int statusCode = apiResponse.statusCode();
        String responseBody = apiResponse.body();

        JsonObject responseData = null;

        try {

            JsonElement element =
                    JsonParser.parseString(responseBody);

            if (element.isJsonObject()) {
                responseData = element.getAsJsonObject();
            }

        } catch (RuntimeException e) {
        }

        if (statusCode == 200) {

            if (responseData == null
                    || !responseData.has("patient_id")
                    || !responseData.has("name")
                    || responseData.get("patient_id").isJsonNull()
                    || responseData.get("name").isJsonNull()) {

                request.setAttribute(
                        "errorMessage",
                        "Invalid response from Patient Service"
                );

                request.getRequestDispatcher("/login.jsp")
                        .forward(request, response);

                return;
            }

            int patientId;
            String patientName;

            try {

                patientId = responseData.get("patient_id").getAsInt();

                patientName = responseData.get("name").getAsString();

            } catch (RuntimeException e) {

                request.setAttribute(
                        "errorMessage",
                        "Invalid response from Patient Service"
                );

                request.getRequestDispatcher("/login.jsp")
                        .forward(request, response);

                return;
            }

            if (patientId <= 0 || patientName.isBlank()) {

                request.setAttribute(
                        "errorMessage",
                        "Invalid response from Patient Service"
                );

                request.getRequestDispatcher("/login.jsp")
                        .forward(request, response);

                return;
            }

            HttpSession oldSession = request.getSession(false);

            if (oldSession != null) {
                oldSession.invalidate();
            }

            HttpSession session = request.getSession(true);

            session.setAttribute("patient_id", patientId);
            session.setAttribute("patient_name", patientName);

            response.sendRedirect(
                    request.getContextPath() + "/index.jsp"
            );

            return;
        }

        if (statusCode == 503) {

            request.setAttribute(
                    "errorMessage",
                    "This service is temporarily unavailable, please try again"
            );

            request.getRequestDispatcher("/login.jsp")
                    .forward(request, response);

            return;
        }

        String errorMessage = "Login failed. Please try again.";

        if (responseData != null
                && responseData.has("error")
                && responseData.get("error").isJsonObject()) {

            JsonObject error =
                    responseData.getAsJsonObject("error");

            if (error.has("message")
                    && !error.get("message").isJsonNull()) {

                errorMessage =
                        error.get("message").getAsString();
            }
        }

        request.setAttribute("errorMessage", errorMessage);

        request.getRequestDispatcher("/login.jsp")
                .forward(request, response);
    }
}
