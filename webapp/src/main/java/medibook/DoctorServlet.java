package medibook;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Set;
import java.util.TreeSet;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/**
 * Shows the list of doctors (index.jsp), optionally filtered by specialty.
 * Calls Doctor & Schedule: GET /api/doctors[?specialty=...]
 */
@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        req.setCharacterEncoding("UTF-8");
        String specialty = Html.clean(req.getParameter("specialty"));

        JsonArray doctors = new JsonArray();
        Set<String> specialties = new TreeSet<>();
        String error = null;

        try {
            String url = Config.DOCTOR_URL + "/api/doctors";
            if (!specialty.isEmpty()) {
                url += "?specialty=" + URLEncoder.encode(specialty, StandardCharsets.UTF_8);
            }
            ApiClient.Response r = ApiClient.get(url);

            if (r.isOk() && r.body != null && r.body.isJsonArray()) {
                doctors = r.body.getAsJsonArray();
                collectSpecialties(doctors, specialties);
            } else {
                error = r.errorMessage();
            }

            // When a filter is active, the list above only holds one specialty.
            // Load the full list once so the dropdown still offers every option.
            if (error == null && !specialty.isEmpty()) {
                ApiClient.Response all = ApiClient.get(Config.DOCTOR_URL + "/api/doctors");
                if (all.isOk() && all.body != null && all.body.isJsonArray()) {
                    collectSpecialties(all.body.getAsJsonArray(), specialties);
                }
            }
        } catch (ApiClient.ServiceUnavailableException e) {
            error = Config.UNAVAILABLE_MESSAGE;
        }

        if (!specialty.isEmpty()) {
            specialties.add(specialty); // keep the chosen option visible
        }

        req.setAttribute("doctors", doctors);
        req.setAttribute("specialties", specialties);
        req.setAttribute("selectedSpecialty", specialty);
        req.setAttribute("error", error);
        req.getRequestDispatcher("/index.jsp").forward(req, resp);
    }

    private static void collectSpecialties(JsonArray doctors, Set<String> out) {
        for (JsonElement el : doctors) {
            if (el.isJsonObject()) {
                JsonObject d = el.getAsJsonObject();
                if (d.has("specialty") && !d.get("specialty").isJsonNull()) {
                    out.add(d.get("specialty").getAsString());
                }
            }
        }
    }
}
