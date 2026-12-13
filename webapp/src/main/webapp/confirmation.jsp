<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.google.gson.JsonElement, com.google.gson.JsonObject, medibook.Config, medibook.Html" %>
<%!
    private static JsonObject obj(JsonObject o, String key) {
        if (o == null || !o.has(key)) return null;
        JsonElement e = o.get(key);
        return e.isJsonObject() ? e.getAsJsonObject() : null;
    }
    private static String text(JsonObject o, String key) {
        if (o == null || !o.has(key) || o.get(key).isJsonNull()) return "-";
        return o.get(key).getAsString();
    }
    private static double number(JsonObject o, String key) {
        if (o == null || !o.has(key) || o.get(key).isJsonNull()) return 0;
        return o.get(key).getAsDouble();
    }
%>
<%
    String ctx = request.getContextPath();
    JsonObject booking = (JsonObject) request.getAttribute("booking");
    String error = (String) request.getAttribute("error");
    Integer doctorId = (Integer) request.getAttribute("doctorId");

    // Opened directly (not through BookServlet)? Go back to the doctor list.
    if (booking == null && error == null) {
        response.sendRedirect(ctx + "/doctors");
        return;
    }
    JsonObject doctor = obj(booking, "doctor");
    JsonObject slot = obj(booking, "slot");
    JsonObject invoice = obj(booking, "invoice");
    boolean notificationSent = booking != null && "SENT".equals(text(booking, "notification"));
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Booking - <%= Html.escape(Config.CLINIC_NAME) %></title>
</head>
<body>
<%@ include file="header.jspf" %>
<main>
    <% if (booking == null) { %>
        <h1>Your booking was not completed</h1>
        <p class="error"><%= Html.escape(error) %></p>
        <div class="bk-actions">
            <% if (doctorId != null && doctorId > 0) { %>
                <a class="bk-btn" href="<%= ctx %>/slots?doctor_id=<%= doctorId %>">Choose another slot</a>
            <% } %>
            <a class="bk-btn alt" href="<%= ctx %>/doctors">Back to doctors</a>
        </div>
    <% } else { %>
        <div class="bk-card">
            <h1>Appointment confirmed</h1>
            <p class="bk-big">Appointment #<%= Html.escape(text(booking, "appointment_id")) %></p>

            <table class="bk-table">
                <tr><td>Doctor</td><td><%= Html.escape(text(doctor, "name")) %></td></tr>
                <tr><td>Room</td><td><%= Html.escape(text(doctor, "room")) %></td></tr>
                <tr><td>Date</td><td><%= Html.escape(text(slot, "slot_date")) %></td></tr>
                <tr><td>Time</td><td><%= Html.escape(text(slot, "start_time")) %></td></tr>
                <tr class="bk-total"><td>Amount due</td><td><%= Html.money(number(invoice, "total")) %></td></tr>
            </table>

            <% if (notificationSent) { %>
                <p class="bk-ok">A confirmation message was sent to you.</p>
            <% } else { %>
                <p class="bk-warn">Your appointment is confirmed, but we could not send the confirmation message.</p>
            <% } %>

            <div class="bk-actions">
                <a class="bk-btn" href="<%= ctx %>/doctors">Back to doctors</a>
            </div>
        </div>
    <% } %>
</main>
</body>
</html>
