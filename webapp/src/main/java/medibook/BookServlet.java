package medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;

/**
 * Step 2 of booking: the "Confirm booking" button of book.jsp posts here.
 * Calls Appointment POST /api/appointments/book and shows confirmation.jsp.
 * The Appointment service does all the work (reserve slot, invoice, notification).
 */
@WebServlet("/confirm")
public class BookServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        // Opening /confirm directly makes no sense: go back to the doctors
        resp.sendRedirect(req.getContextPath() + "/doctors");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        req.setCharacterEncoding("UTF-8");

        HttpSession session = req.getSession(false);
        Integer patientId = (session == null) ? null
                : (Integer) session.getAttribute(Config.SESSION_PATIENT_ID);
        if (patientId == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }

        int doctorId = parsePositiveInt(req.getParameter("doctor_id"));
        int slotId = parsePositiveInt(req.getParameter("slot_id"));

        // The reason column is VARCHAR(255)
        String reason = Html.clean(req.getParameter("reason"));
        if (reason.length() > 255) {
            reason = reason.substring(0, 255);
        }

        JsonObject booking = null;
        String error = null;

        if (doctorId < 0 || slotId < 0) {
            error = "Please choose a doctor and a time slot first.";
        } else {
            JsonObject body = new JsonObject();
            body.addProperty("patient_id", patientId);
            body.addProperty("doctor_id", doctorId);
            body.addProperty("slot_id", slotId);
            body.addProperty("reason", reason); // the service requires this field, even if empty

            try {
                ApiClient.Response r = ApiClient.post(
                        Config.APPOINTMENT_URL + "/api/appointments/book", body);
                if (r.status == 201 && r.asObject() != null) {
                    booking = r.asObject();
                } else if (r.status == 503) {
                    error = Config.UNAVAILABLE_MESSAGE;
                } else {
                    error = r.errorMessage(); // e.g. 409: the slot was taken a moment ago
                }
            } catch (ApiClient.ServiceUnavailableException e) {
                error = Config.UNAVAILABLE_MESSAGE;
            }
        }

        req.setAttribute("booking", booking);
        req.setAttribute("error", error);
        req.setAttribute("doctorId", doctorId);
        req.getRequestDispatcher("/confirmation.jsp").forward(req, resp);
    }

    private static int parsePositiveInt(String text) {
        try {
            int n = Integer.parseInt(text);
            return n > 0 ? n : -1;
        } catch (NumberFormatException e) {
            return -1;
        }
    }
}
