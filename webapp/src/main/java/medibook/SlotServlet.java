package medibook;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/**
 * Shows the available slots of one doctor, grouped by date (slots.jsp).
 * Calls Doctor & Schedule:
 *   GET /api/doctors/{id}
 *   GET /api/doctors/{id}/slots[?date=YYYY-MM-DD]
 */
@WebServlet("/slots")
public class SlotServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        req.setCharacterEncoding("UTF-8");

        String doctorIdText = Html.clean(req.getParameter("doctor_id"));
        String date = Html.clean(req.getParameter("date"));

        Map<String, List<JsonObject>> slotsByDate = new LinkedHashMap<>();
        JsonObject doctor = null;
        String error = null;

        int doctorId = parsePositiveInt(doctorIdText);
        if (doctorId < 0) {
            error = "Please choose a doctor first.";
        } else if (!date.isEmpty() && !isValidDate(date)) {
            error = "The date must be in the format YYYY-MM-DD.";
            date = "";
        }

        if (error == null) {
            try {
                ApiClient.Response dr = ApiClient.get(Config.DOCTOR_URL + "/api/doctors/" + doctorId);
                if (dr.isOk() && dr.asObject() != null) {
                    doctor = dr.asObject();

                    String url = Config.DOCTOR_URL + "/api/doctors/" + doctorId + "/slots";
                    if (!date.isEmpty()) {
                        url += "?date=" + URLEncoder.encode(date, StandardCharsets.UTF_8);
                    }
                    ApiClient.Response sr = ApiClient.get(url);

                    if (sr.isOk() && sr.body != null && sr.body.isJsonArray()) {
                        // The service already sorts by date and time; LinkedHashMap keeps that order.
                        for (JsonElement el : sr.body.getAsJsonArray()) {
                            if (!el.isJsonObject()) {
                                continue;
                            }
                            JsonObject slot = el.getAsJsonObject();
                            String slotDate = slot.get("slot_date").getAsString();
                            slotsByDate.computeIfAbsent(slotDate, k -> new ArrayList<>()).add(slot);
                        }
                    } else {
                        error = sr.errorMessage();
                    }
                } else {
                    error = dr.errorMessage();
                }
            } catch (ApiClient.ServiceUnavailableException e) {
                error = Config.UNAVAILABLE_MESSAGE;
            }
        }

        req.setAttribute("doctor", doctor);
        req.setAttribute("slotsByDate", slotsByDate);
        req.setAttribute("selectedDate", date);
        req.setAttribute("doctorId", doctorId);
        req.setAttribute("error", error);
        req.getRequestDispatcher("/slots.jsp").forward(req, resp);
    }

    /** Returns the number if it is a positive integer, otherwise -1. */
    private static int parsePositiveInt(String text) {
        try {
            int n = Integer.parseInt(text);
            return n > 0 ? n : -1;
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    private static boolean isValidDate(String text) {
        try {
            LocalDate.parse(text); // ISO format YYYY-MM-DD
            return true;
        } catch (DateTimeParseException e) {
            return false;
        }
    }
}
