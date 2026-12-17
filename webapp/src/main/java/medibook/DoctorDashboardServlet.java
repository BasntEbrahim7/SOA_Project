package medibook;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;

/**
 * F1 Doctor dashboard (doctor.jsp).
 *
 * GET  /doctor-dashboard?doctor_id=1&date=2026-12-27
 *      shows that doctor's appointments for the day, with patient names.
 *      Calls Doctor      GET /api/doctors
 *            Appointment GET /api/appointments?doctor_id=..&date=..
 *
 * POST /doctor-dashboard   (the "Mark completed" button)
 *      calls Appointment PUT /api/appointments/{id}/complete
 *      then redirects back to the same doctor and date.
 */
@WebServlet("/doctor-dashboard")
public class DoctorDashboardServlet extends HttpServlet {

    // One-time messages that doPost leaves for the next doGet
    private static final String FLASH_OK = "dash_ok";
    private static final String FLASH_ERROR = "dash_error";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        req.setCharacterEncoding("UTF-8");

        String doctorIdText = Html.clean(req.getParameter("doctor_id"));
        String date = Html.clean(req.getParameter("date"));

        // Read the messages left by doPost, then remove them so they show only once
        HttpSession session = req.getSession();
        String okMessage = (String) session.getAttribute(FLASH_OK);
        String error = (String) session.getAttribute(FLASH_ERROR);
        session.removeAttribute(FLASH_OK);
        session.removeAttribute(FLASH_ERROR);

        JsonArray doctors = new JsonArray();
        JsonArray appointments = null; // null = nothing searched yet
        String doctorName = null;
        boolean doctorsLoaded = false;

        try {
            ApiClient.Response dr = ApiClient.get(Config.DOCTOR_URL + "/api/doctors");
            if (dr.isOk() && dr.body != null && dr.body.isJsonArray()) {
                doctors = dr.body.getAsJsonArray();
                doctorsLoaded = true;
            } else {
                error = (dr.status == 503) ? Config.UNAVAILABLE_MESSAGE : dr.errorMessage();
            }

            boolean searched = !doctorIdText.isEmpty() || !date.isEmpty();
            if (doctorsLoaded && searched) {
                int doctorId = parsePositiveInt(doctorIdText);
                if (doctorId < 0) {
                    error = "Please choose a doctor.";
                } else if (date.isEmpty() || !isValidDate(date)) {
                    error = "Please choose a date.";
                } else {
                    doctorName = findDoctorName(doctors, doctorId);

                    String url = Config.APPOINTMENT_URL + "/api/appointments?doctor_id=" + doctorId
                            + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8);
                    ApiClient.Response ar = ApiClient.get(url);

                    if (ar.isOk() && ar.body != null && ar.body.isJsonArray()) {
                        appointments = ar.body.getAsJsonArray();
                    } else if (ar.status == 503) {
                        error = Config.UNAVAILABLE_MESSAGE;
                    } else {
                        error = ar.errorMessage();
                    }
                }
            }
        } catch (ApiClient.ServiceUnavailableException e) {
            error = Config.UNAVAILABLE_MESSAGE;
        }

        req.setAttribute("dashboardPage", Boolean.TRUE); // tells doctor.jsp it was opened through the servlet
        req.setAttribute("doctors", doctors);
        req.setAttribute("appointments", appointments);
        req.setAttribute("doctorName", doctorName);
        req.setAttribute("selectedDoctorId", doctorIdText);
        req.setAttribute("selectedDate", date);
        req.setAttribute("okMessage", okMessage);
        req.setAttribute("error", error);
        req.getRequestDispatcher("/doctor.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp) throws IOException {

        req.setCharacterEncoding("UTF-8");

        int appointmentId = parsePositiveInt(req.getParameter("appointment_id"));
        String doctorIdText = Html.clean(req.getParameter("doctor_id"));
        String date = Html.clean(req.getParameter("date"));

        HttpSession session = req.getSession();

        if (appointmentId < 0) {
            session.setAttribute(FLASH_ERROR, "Invalid appointment.");
        } else {
            try {
                ApiClient.Response r = ApiClient.put(
                        Config.APPOINTMENT_URL + "/api/appointments/" + appointmentId + "/complete", null);

                if (r.isOk()) {
                    String message = "Appointment #" + appointmentId + " was marked as completed.";
                    JsonObject data = r.asObject();
                    if (data != null && data.has("notification")
                            && "FAILED".equals(data.get("notification").getAsString())) {
                        message += " The message to the patient could not be sent.";
                    }
                    session.setAttribute(FLASH_OK, message);
                } else if (r.status == 503) {
                    session.setAttribute(FLASH_ERROR, Config.UNAVAILABLE_MESSAGE);
                } else {
                    session.setAttribute(FLASH_ERROR, r.errorMessage()); // e.g. 409: already completed
                }
            } catch (ApiClient.ServiceUnavailableException e) {
                session.setAttribute(FLASH_ERROR, Config.UNAVAILABLE_MESSAGE);
            }
        }

        // Back to the same doctor and date
        String back = req.getContextPath() + "/doctor-dashboard";
        if (!doctorIdText.isEmpty() || !date.isEmpty()) {
            back += "?doctor_id=" + URLEncoder.encode(doctorIdText, StandardCharsets.UTF_8)
                    + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8);
        }
        resp.sendRedirect(back);
    }

    private static String findDoctorName(JsonArray doctors, int doctorId) {
        for (JsonElement el : doctors) {
            if (el.isJsonObject()) {
                JsonObject d = el.getAsJsonObject();
                if (d.has("doctor_id") && d.get("doctor_id").getAsInt() == doctorId) {
                    return d.get("name").getAsString();
                }
            }
        }
        return null;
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
            LocalDate.parse(text); // YYYY-MM-DD
            return true;
        } catch (DateTimeParseException e) {
            return false;
        }
    }
}
