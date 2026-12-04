package medibook;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/**
 * The only class that talks HTTP to the Flask services.
 * Every servlet uses it, so timeouts and error handling are written once.
 */
public final class ApiClient {

    private ApiClient() { }

    /** Thrown when a service is down, refuses the connection or is too slow. */
    public static class ServiceUnavailableException extends Exception {
        public ServiceUnavailableException(String message, Throwable cause) {
            super(message, cause);
        }
    }

    /** The reply of a service: HTTP status + parsed JSON. */
    public static class Response {
        public final int status;
        public final JsonElement body; // can be an object OR an array (list of doctors)

        Response(int status, JsonElement body) {
            this.status = status;
            this.body = body;
        }

        public boolean isOk() {
            return status >= 200 && status < 300;
        }

        /** The body as an object, or null if the service sent a list. */
        public JsonObject asObject() {
            return (body != null && body.isJsonObject()) ? body.getAsJsonObject() : null;
        }

        /** Takes error.message from {"error": {"code": ..., "message": ...}}. */
        public String errorMessage() {
            JsonObject obj = asObject();
            if (obj != null && obj.has("error") && obj.get("error").isJsonObject()) {
                JsonObject err = obj.getAsJsonObject("error");
                if (err.has("message")) {
                    return err.get("message").getAsString();
                }
            }
            return "Unexpected reply from the service (status " + status + ")";
        }
    }

    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(Config.TIMEOUT_SECONDS))
            .build();

    public static Response get(String url) throws ServiceUnavailableException {
        HttpRequest req = base(url).GET().build();
        return send(req);
    }

    public static Response post(String url, JsonObject json) throws ServiceUnavailableException {
        HttpRequest req = base(url)
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(json.toString()))
                .build();
        return send(req);
    }

    public static Response put(String url, JsonObject json) throws ServiceUnavailableException {
        String text = (json == null) ? "{}" : json.toString();
        HttpRequest req = base(url)
                .header("Content-Type", "application/json")
                .PUT(HttpRequest.BodyPublishers.ofString(text))
                .build();
        return send(req);
    }

    private static HttpRequest.Builder base(String url) {
        return HttpRequest.newBuilder()
                .uri(URI.create(url))
                .timeout(Duration.ofSeconds(Config.TIMEOUT_SECONDS))
                .header("Accept", "application/json");
    }

    private static Response send(HttpRequest req) throws ServiceUnavailableException {
        try {
            HttpResponse<String> res = CLIENT.send(req, HttpResponse.BodyHandlers.ofString());
            JsonElement body = null;
            try {
                body = JsonParser.parseString(res.body());
            } catch (Exception ignored) {
                // body was not JSON; leave it null
            }
            return new Response(res.statusCode(), body);
        } catch (IOException e) {
            // connection refused, timeout, ... = the service is down
            throw new ServiceUnavailableException(Config.UNAVAILABLE_MESSAGE, e);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServiceUnavailableException(Config.UNAVAILABLE_MESSAGE, e);
        }
    }
}
