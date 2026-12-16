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
import java.util.HashMap;
import java.util.Map;

/** Shows the logged-in patient's appointments (calls Patient .../appointments). */
@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        HttpSession session = req.getSession(false);
        Integer patientId = (session == null) ? null
                : (Integer) session.getAttribute(Config.SESSION_PATIENT_ID);
        if (patientId == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }

        JsonArray list = new JsonArray();
        String error = null;

        try {
            ApiClient.Response r = ApiClient.get(
                    Config.PATIENT_URL + "/api/patients/" + patientId + "/appointments");
            if (r.isOk()) {
                JsonArray source = extractList(r.body);
                Map<Integer, String> doctorNames = new HashMap<>();
                for (JsonElement e : source) {
                    if (e.isJsonObject()) {
                        list.add(enrich(e.getAsJsonObject(), doctorNames));
                    }
                }
            } else if (r.status == 503) {
                error = Config.UNAVAILABLE_MESSAGE;
            } else {
                error = r.errorMessage();
            }
        } catch (ApiClient.ServiceUnavailableException e) {
            error = Config.UNAVAILABLE_MESSAGE;
        }

        req.setAttribute("appointments", list);
        req.setAttribute("error", error);
        req.setAttribute("msg", req.getParameter("msg"));
        req.getRequestDispatcher("/myappointments.jsp").forward(req, resp);
    }

    /** The reply is the profile plus a list; accept a plain list too. */
    private static JsonArray extractList(JsonElement body) {
        if (body == null) return new JsonArray();
        if (body.isJsonArray()) return body.getAsJsonArray();
        if (body.isJsonObject()) {
            JsonObject o = body.getAsJsonObject();
            if (o.has("appointments") && o.get("appointments").isJsonArray()) {
                return o.getAsJsonArray("appointments");
            }
        }
        return new JsonArray();
    }

    /** Adds doctor_name, slot_date and start_time. If Doctor is down, shows "-". */
    private static JsonObject enrich(JsonObject a, Map<Integer, String> doctorNames) {
        a.addProperty("doctor_name", "-");
        a.addProperty("slot_date", "-");
        a.addProperty("start_time", "-");
        try {
            if (a.has("doctor_id")) {
                int doctorId = a.get("doctor_id").getAsInt();
                String name = doctorNames.get(doctorId);
                if (name == null) {
                    ApiClient.Response d = ApiClient.get(Config.DOCTOR_URL + "/api/doctors/" + doctorId);
                    if (d.isOk() && d.asObject() != null) {
                        name = d.asObject().get("name").getAsString();
                        doctorNames.put(doctorId, name);
                    }
                }
                if (name != null) a.addProperty("doctor_name", name);
            }
            if (a.has("slot_id")) {
                ApiClient.Response s = ApiClient.get(
                        Config.DOCTOR_URL + "/api/slots/" + a.get("slot_id").getAsInt());
                if (s.isOk() && s.asObject() != null) {
                    a.addProperty("slot_date", s.asObject().get("slot_date").getAsString());
                    a.addProperty("start_time", s.asObject().get("start_time").getAsString());
                }
            }
        } catch (ApiClient.ServiceUnavailableException e) {
            // keep the "-" values: the list still shows
        }
        return a;
    }
}