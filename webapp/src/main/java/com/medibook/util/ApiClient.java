package com.medibook.util;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * Small helper used by the Phase 3 servlets to call the REST services.
 * It only throws IOException when a service cannot be reached; HTTP errors
 * (4xx / 5xx) are returned as a Result so the servlet can show error.message.
 */
public final class ApiClient {

    public static final String UNAVAILABLE =
            "This service is temporarily unavailable, please try again";

    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();
    private static final Gson GSON = new Gson();

    private ApiClient() {}

    public static final class Result {
        public final int status;
        public final String body;

        Result(int status, String body) {
            this.status = status;
            this.body = body;
        }

        public boolean isOk() {
            return status >= 200 && status < 300;
        }

        /** Parses the JSON body into a Map (object) or List (array); null if it is not valid JSON. */
        public Object json() {
            try {
                return GSON.fromJson(body, Object.class);
            } catch (RuntimeException e) {
                return null;
            }
        }

        /** The service's error.message, or a generic message when there is none. */
        public String errorMessage() {
            try {
                JsonElement root = JsonParser.parseString(body);
                if (root.isJsonObject() && root.getAsJsonObject().has("error")) {
                    JsonElement err = root.getAsJsonObject().get("error");
                    if (err.isJsonObject() && err.getAsJsonObject().has("message")
                            && !err.getAsJsonObject().get("message").isJsonNull()) {
                        return err.getAsJsonObject().get("message").getAsString();
                    }
                }
            } catch (RuntimeException ignored) {
                // fall through
            }
            return status >= 500
                    ? UNAVAILABLE
                    : "The request could not be completed (error " + status + ").";
        }
    }

    public static Result get(String url) throws IOException {
        return send(HttpRequest.newBuilder().uri(URI.create(url)).GET());
    }

    /** PUT with an optional JSON body (pass null for no body). */
    public static Result put(String url, JsonObject body) throws IOException {
        HttpRequest.Builder b = HttpRequest.newBuilder().uri(URI.create(url));
        if (body == null) {
            b.PUT(HttpRequest.BodyPublishers.noBody());
        } else {
            b.header("Content-Type", "application/json");
            b.PUT(HttpRequest.BodyPublishers.ofString(body.toString()));
        }
        return send(b);
    }

    private static Result send(HttpRequest.Builder builder) throws IOException {
        HttpRequest request = builder
                .header("Accept", "application/json")
                .timeout(Duration.ofSeconds(20))
                .build();
        try {
            HttpResponse<String> response = CLIENT.send(request, HttpResponse.BodyHandlers.ofString());
            return new Result(response.statusCode(), response.body());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IOException("Request interrupted", e);
        }
    }
}
