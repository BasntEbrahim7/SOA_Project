package medibook;

import java.io.IOException;

import com.google.gson.JsonObject;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

@WebServlet("/login")
public class LoginServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/login.jsp");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        req.setCharacterEncoding("UTF-8");

        String email = Html.clean(req.getParameter("email"));
        String password = req.getParameter("password") == null ? "" : req.getParameter("password");

        JsonObject body = new JsonObject();
        body.addProperty("email", email);
        body.addProperty("password", password);

        String error;
        try {
            ApiClient.Response r = ApiClient.post(Config.PATIENT_URL + "/api/patients/login", body);
            JsonObject data = r.asObject();

            if (r.status == 200 && data != null && data.has("patient_id")) {
                // Drop any old session and make a fresh one (safer)
                HttpSession old = req.getSession(false);
                if (old != null) {
                    old.invalidate();
                }
                HttpSession session = req.getSession(true);
                session.setAttribute(Config.SESSION_PATIENT_ID, data.get("patient_id").getAsInt());
                session.setAttribute(Config.SESSION_PATIENT_NAME, data.get("name").getAsString());

                resp.sendRedirect(req.getContextPath() + "/doctors");
                return;
            }
            error = r.errorMessage(); 
        } catch (ApiClient.ServiceUnavailableException e) {
            error = Config.UNAVAILABLE_MESSAGE;
        }

        req.setAttribute("error", error);
        req.setAttribute("email", email);
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
    }
}
