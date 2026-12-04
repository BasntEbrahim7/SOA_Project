package medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

/** Receives the register form and sends it to the Patient service. */
@WebServlet("/register")
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/register.jsp");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {

        req.setCharacterEncoding("UTF-8");

        String name = Html.clean(req.getParameter("name"));
        String email = Html.clean(req.getParameter("email"));
        String phone = Html.clean(req.getParameter("phone"));
        String password = req.getParameter("password") == null ? "" : req.getParameter("password");
        String plan = Html.clean(req.getParameter("insurance_plan_code"));

        // Build the JSON with Gson (never by joining strings)
        JsonObject body = new JsonObject();
        body.addProperty("name", name);
        body.addProperty("email", email);
        body.addProperty("phone", phone);
        body.addProperty("password", password);
        if (!plan.isEmpty()) {
            body.addProperty("insurance_plan_code", plan);
        }

        String error;
        try {
            ApiClient.Response r = ApiClient.post(Config.PATIENT_URL + "/api/patients/register", body);
            if (r.status == 201) {
                resp.sendRedirect(req.getContextPath() + "/login.jsp?registered=1");
                return;
            }
            error = r.errorMessage(); // e.g. "Email already exists"
        } catch (ApiClient.ServiceUnavailableException e) {
            error = Config.UNAVAILABLE_MESSAGE;
        }

        // Back to the form with the message, keeping what the user typed (not the password)
        req.setAttribute("error", error);
        req.setAttribute("name", name);
        req.setAttribute("email", email);
        req.setAttribute("phone", phone);
        req.setAttribute("plan", plan);
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }
}
