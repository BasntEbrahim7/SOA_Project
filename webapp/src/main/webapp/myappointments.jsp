<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.google.gson.JsonArray, com.google.gson.JsonElement, com.google.gson.JsonObject, medibook.Config, medibook.Html" %>
<%!
    private static String text(JsonObject o, String key) {
        if (o == null || !o.has(key) || o.get(key).isJsonNull()) return "-";
        return o.get(key).getAsString();
    }
%>
<%
    String ctx = request.getContextPath();
    // Opened directly (not through MyAppointmentsServlet)? Send the browser there.
    if (request.getAttribute("appointments") == null && request.getAttribute("error") == null) {
        response.sendRedirect(ctx + "/my-appointments");
        return;
    }
    JsonArray appointments = (JsonArray) request.getAttribute("appointments");
    String error = (String) request.getAttribute("error");
    String msg = (String) request.getAttribute("msg");
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>My appointments - <%= Html.escape(Config.CLINIC_NAME) %></title>
</head>
<body>
<%@ include file="header.jspf" %>
<main>
    <h1>My appointments</h1>

    <% if ("cancelled".equals(msg)) { %>
        <p>Your appointment was cancelled.</p>
    <% } %>

    <% if (error != null) { %>
        <p class="error"><%= Html.escape(error) %></p>
    <% } else if (appointments == null || appointments.size() == 0) { %>
        <p>You have no appointments yet.</p>
        <a class="bk-btn" href="<%= ctx %>/doctors">Book an appointment</a>
    <% } else { %>
        <table class="bk-table">
            <tr>
                <th>#</th><th>Doctor</th><th>Date</th><th>Time</th>
                <th>Reason</th><th>Status</th><th></th>
            </tr>
            <% for (JsonElement el : appointments) {
                   JsonObject a = el.getAsJsonObject();
                   String status = text(a, "status");
            %>
            <tr>
                <td><%= Html.escape(text(a, "appointment_id")) %></td>
                <td><%= Html.escape(text(a, "doctor_name")) %></td>
                <td><%= Html.escape(text(a, "slot_date")) %></td>
                <td><%= Html.escape(text(a, "start_time")) %></td>
                <td><%= Html.escape(text(a, "reason")) %></td>
                <td><%= Html.escape(status) %></td>
                <td>
                    <% if ("CONFIRMED".equals(status)) { %>
                    <form method="post" action="<%= ctx %>/cancel"
                          onsubmit="return confirm('Cancel this appointment?');">
                        <input type="hidden" name="appointment_id"
                               value="<%= Html.escape(text(a, "appointment_id")) %>">
                        <button type="submit">Cancel</button>
                    </form>
                    <% } %>
                </td>
            </tr>
            <% } %>
        </table>
    <% } %>
</main>
</body>
</html>