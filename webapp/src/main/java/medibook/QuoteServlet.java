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
 * Step 1 of booking: shows the summary + price breakdown (book.jsp).
 * The link comes from slots.jsp:  book?doctor_id=1&slot_id=2
 * Calls:
 *   Doctor  GET /api/doctors/{id}
 *   Doctor  GET /api/slots/{id}
 *   Billing POST /api/billing/quote   (saves nothing)
 */
@WebServlet("/book")
public class QuoteServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        req.setCharacterEncoding("UTF-8");

        // The patient comes from the session, never from the URL or the form
        HttpSession session = req.getSession(false);
        Integer patientId = (session == null) ? null
                : (Integer) session.getAttribute(Config.SESSION_PATIENT_ID);
        if (patientId == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return;
        }

        int doctorId = parsePositiveInt(req.getParameter("doctor_id"));
        int slotId = parsePositiveInt(req.getParameter("slot_id"));

        JsonObject doctor = null;
        JsonObject slot = null;
        JsonObject quote = null;
        String error = null;

        if (doctorId < 0 || slotId < 0) {
            error = "Please choose a doctor and a time slot first.";
        } else {
            try {
                ApiClient.Response dr = ApiClient.get(Config.DOCTOR_URL + "/api/doctors/" + doctorId);
                if (!dr.isOk() || dr.asObject() == null) {
                    error = dr.errorMessage();
                } else {
                    doctor = dr.asObject();

                    ApiClient.Response sr = ApiClient.get(Config.DOCTOR_URL + "/api/slots/" + slotId);
                    if (!sr.isOk() || sr.asObject() == null) {
                        error = sr.errorMessage();
                    } else {
                        slot = sr.asObject();

                        if (slot.get("doctor_id").getAsInt() != doctorId) {
                            error = "This slot does not belong to the selected doctor.";
                        } else if ("BOOKED".equals(slot.get("status").getAsString())) {
                            error = "This slot has just been booked. Please choose another one.";
                        } else {
                            JsonObject body = new JsonObject();
                            body.addProperty("patient_id", patientId);
                            body.addProperty("doctor_id", doctorId);
                            ApiClient.Response qr = ApiClient.post(
                                    Config.BILLING_URL + "/api/billing/quote", body);
                            if (qr.isOk() && qr.asObject() != null) {
                                quote = qr.asObject();
                            } else if (qr.status == 503) {
                                error = Config.UNAVAILABLE_MESSAGE;
                            } else {
                                error = qr.errorMessage();
                            }
                        }
                    }
                }
            } catch (ApiClient.ServiceUnavailableException e) {
                error = Config.UNAVAILABLE_MESSAGE;
            }
        }

        req.setAttribute("bookingPage", Boolean.TRUE); // tells book.jsp it was opened through the servlet
        req.setAttribute("doctor", doctor);
        req.setAttribute("slot", slot);
        req.setAttribute("quote", quote);
        req.setAttribute("doctorId", doctorId);
        req.setAttribute("slotId", slotId);
        req.setAttribute("error", error);
        req.getRequestDispatcher("/book.jsp").forward(req, resp);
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
}
