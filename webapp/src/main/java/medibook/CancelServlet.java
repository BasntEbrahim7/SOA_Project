package medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import java.io.IOException;

/** The Cancel button of myappointments.jsp posts here. Calls Appointment PUT .../cancel. */
@WebServlet("/cancel")
public class CancelServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/my-appointments");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        HttpSession session = req.getSession(false);
        Integer patientId = (session == null) ? null
                : (Integer) session.getAttribute(Config.SESSION_PATIENT_ID);
        if (patientId == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }

        int appointmentId = parsePositiveInt(req.getParameter("appointment_id"));
        String error = null;

        if (appointmentId < 0) {
            error = "Please choose an appointment to cancel.";
        } else {
            try {
                // A patient may only cancel their own appointments
                ApiClient.Response check = ApiClient.get(
                        Config.APPOINTMENT_URL + "/api/appointments/" + appointmentId);
                if (!check.isOk() || check.asObject() == null) {
                    error = (check.status == 503) ? Config.UNAVAILABLE_MESSAGE : check.errorMessage();
                } else if (check.asObject().get("patient_id").getAsInt() != patientId) {
                    error = "You can only cancel your own appointments.";
                } else {
                    ApiClient.Response r = ApiClient.put(
                            Config.APPOINTMENT_URL + "/api/appointments/" + appointmentId + "/cancel",
                            new JsonObject());
                    if (!r.isOk()) {
                        error = (r.status == 503) ? Config.UNAVAILABLE_MESSAGE : r.errorMessage();
                    }
                }
            } catch (ApiClient.ServiceUnavailableException e) {
                error = Config.UNAVAILABLE_MESSAGE;
            }
        }

        if (error != null) {
            req.setAttribute("error", error);
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
        } else {
            resp.sendRedirect(req.getContextPath() + "/my-appointments?msg=cancelled");
        }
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