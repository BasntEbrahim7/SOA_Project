<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.Set, com.google.gson.JsonArray, com.google.gson.JsonElement, com.google.gson.JsonObject, medibook.Config, medibook.Html" %>
<%
    // Opened directly (for example http://localhost:8080/medibook/)? Let the servlet load the data first.
    if (request.getAttribute("doctors") == null) {
        request.getRequestDispatcher("/doctors").forward(request, response);
        return;
    }
    JsonArray doctors = (JsonArray) request.getAttribute("doctors");
    @SuppressWarnings("unchecked")
    Set<String> specialties = (Set<String>) request.getAttribute("specialties");
    String selected = (String) request.getAttribute("selectedSpecialty");
    if (selected == null) selected = "";
    String error = (String) request.getAttribute("error");
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Doctors - <%= Html.escape(Config.CLINIC_NAME) %></title>
</head>
<body>
<%@ include file="header.jspf" %>
<main>
    <h1>Our doctors</h1>

    <form class="filter" method="get" action="doctors">
        <label for="specialty">Specialty</label>
        <select id="specialty" name="specialty">
            <option value="">All specialties</option>
            <% if (specialties != null) { for (String s : specialties) { %>
                <option value="<%= Html.escape(s) %>" <%= s.equals(selected) ? "selected" : "" %>><%= Html.escape(s) %></option>
            <% } } %>
        </select>
        <button type="submit">Filter</button>
        <% if (!selected.isEmpty()) { %>
            <a class="clear" href="doctors">Clear filter</a>
        <% } %>
    </form>

    <% if (error != null) { %>
        <p class="error"><%= Html.escape(error) %></p>
    <% } else if (doctors.size() == 0) { %>
        <p class="empty">No doctors found<%= selected.isEmpty() ? "" : " for " + Html.escape(selected) %>.</p>
    <% } else { %>
        <div class="cards">
        <% for (JsonElement el : doctors) {
               JsonObject d = el.getAsJsonObject();
               int id = d.get("doctor_id").getAsInt();
        %>
            <article class="card">
                <h2><%= Html.escape(d.get("name").getAsString()) %></h2>
                <p class="tag"><%= Html.escape(d.get("specialty").getAsString()) %></p>
                <dl>
                    <dt>Consultation fee</dt><dd><%= Html.money(d.get("consultation_fee").getAsDouble()) %></dd>
                    <dt>Room</dt><dd><%= d.get("room").isJsonNull() ? "-" : Html.escape(d.get("room").getAsString()) %></dd>
                </dl>
                <a class="btn" href="slots?doctor_id=<%= id %>">View available slots</a>
            </article>
        <% } %>
        </div>
    <% } %>
</main>
</body>
</html>
