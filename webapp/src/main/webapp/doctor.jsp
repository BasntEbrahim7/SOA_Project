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
    // Opened directly (not through DoctorDashboardServlet)? Let the servlet load the data first.
    if (!Boolean.TRUE.equals(request.getAttribute("dashboardPage"))) {
        response.sendRedirect(ctx + "/doctor-dashboard");
        return;
    }
    JsonArray doctors = (JsonArray) request.getAttribute("doctors");
    JsonArray appointments = (JsonArray) request.getAttribute("appointments");
    String doctorName = (String) request.getAttribute("doctorName");
    String selectedDoctorId = (String) request.getAttribute("selectedDoctorId");
    String selectedDate = (String) request.getAttribute("selectedDate");
    String okMessage = (String) request.getAttribute("okMessage");
    String error = (String) request.getAttribute("error");
    if (selectedDoctorId == null) selectedDoctorId = "";
    if (selectedDate == null) selectedDate = "";
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Doctor dashboard - <%= Html.escape(Config.CLINIC_NAME) %></title>
</head>
<body>
<%@ include file="header.jspf" %>
<main>
    <h1>Doctor dashboard</h1>

    <% if (okMessage != null) { %>
        <p class="notice"><%= Html.escape(okMessage) %></p>
    <% } %>
    <% if (error != null) { %>
        <p class="error"><%= Html.escape(error) %></p>
    <% } %>

    <form class="dash-filter" method="get" action="doctor-dashboard">
        <div class="dash-field">
            <label for="doctor_id">Doctor</label>
            <select id="doctor_id" name="doctor_id">
                <option value="">Choose a doctor</option>
                <% for (JsonElement el : doctors) {
                       JsonObject d = el.getAsJsonObject();
                       String id = text(d, "doctor_id");
                %>
                    <option value="<%= Html.escape(id) %>" <%= id.equals(selectedDoctorId) ? "selected" : "" %>>
                        <%= Html.escape(text(d, "name")) %> (<%= Html.escape(text(d, "specialty")) %>)
                    </option>
                <% } %>
            </select>
        </div>
        <div class="dash-field">
            <label for="date">Date</label>
            <input id="date" name="date" type="date" value="<%= Html.escape(selectedDate) %>">
        </div>
        <button type="submit">Show appointments</button>
    </form>

    <% if (appointments != null) { %>
        <h2><%= Html.escape(doctorName == null ? "Doctor" : doctorName) %> &middot; <%= Html.escape(selectedDate) %></h2>

        <% if (appointments.size() == 0) { %>
            <p class="empty">No appointments for this doctor on this date.</p>
        <% } else { %>
            <div class="dash-wrap">
            <table class="dash-table">
                <thead>
                    <tr><th>Time</th><th>Patient</th><th>Reason</th><th>Status</th><th>Action</th></tr>
                </thead>
                <tbody>
                <% for (JsonElement el : appointments) {
                       JsonObject a = el.getAsJsonObject();
                       String status = text(a, "status");
                %>
                    <tr>
                        <td><%= Html.escape(text(a, "start_time")) %></td>
                        <td><%= Html.escape(text(a, "patient_name")) %></td>
                        <td><%= Html.escape(text(a, "reason")) %></td>
                        <td><span class="dash-status dash-<%= Html.escape(status) %>"><%= Html.escape(status) %></span></td>
                        <td>
                            <% if ("CONFIRMED".equals(status)) { %>
                                <form method="post" action="doctor-dashboard">
                                    <input type="hidden" name="appointment_id" value="<%= Html.escape(text(a, "appointment_id")) %>">
                                    <input type="hidden" name="doctor_id" value="<%= Html.escape(selectedDoctorId) %>">
                                    <input type="hidden" name="date" value="<%= Html.escape(selectedDate) %>">
                                    <button type="submit">Mark completed</button>
                                </form>
                            <% } else { %>
                                -
                            <% } %>
                        </td>
                    </tr>
                <% } %>
                </tbody>
            </table>
            </div>
        <% } %>
    <% } %>
</main>
</body>
</html>
