package medibook;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;


public final class ApiClient {

    private ApiClient() { }

    public static class ServiceUnavailableException extends Exception {
        public ServiceUnavailableException(String message, Throwable cause) {
            super(message, cause);
        }
    }

    public static class Response {
        public final int status;
        public final JsonElement body; 

        Response(int status, JsonElement body) {
            this.status = status;
            this.body = body;
        }

        public boolean isOk() {
            return status >= 200 && status < 300;
        }

        public JsonObject asObject() {
            return (body != null && body.isJsonObject()) ? body.getAsJsonObject() : null;
        }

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
            }
            return new Response(res.statusCode(), body);
        } catch (IOException e) {
            throw new ServiceUnavailableException(Config.UNAVAILABLE_MESSAGE, e);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServiceUnavailableException(Config.UNAVAILABLE_MESSAGE, e);
        }
    }
}
