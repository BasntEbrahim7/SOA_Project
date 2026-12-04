<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.List, java.util.Map, com.google.gson.JsonObject, medibook.Config, medibook.Html" %>
<%
    // Opened directly without going through SlotServlet: send the browser to the doctor list.
    if (request.getAttribute("slotsByDate") == null) {
        response.sendRedirect(request.getContextPath() + "/doctors");
        return;
    }
    JsonObject doctor = (JsonObject) request.getAttribute("doctor");
    @SuppressWarnings("unchecked")
    Map<String, List<JsonObject>> slotsByDate = (Map<String, List<JsonObject>>) request.getAttribute("slotsByDate");
    String selectedDate = (String) request.getAttribute("selectedDate");
    if (selectedDate == null) selectedDate = "";
    Integer doctorId = (Integer) request.getAttribute("doctorId");
    String error = (String) request.getAttribute("error");
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Available slots - <%= Html.escape(Config.CLINIC_NAME) %></title>
</head>
<body>
<%@ include file="header.jspf" %>
<main>
    <p class="back"><a href="${pageContext.request.contextPath}/doctors">&larr; Back to doctors</a></p>

    <% if (error != null) { %>
        <h1>Available slots</h1>
        <p class="error"><%= Html.escape(error) %></p>
    <% } else { %>
        <h1><%= Html.escape(doctor.get("name").getAsString()) %></h1>
        <p class="subtitle">
            <span class="tag"><%= Html.escape(doctor.get("specialty").getAsString()) %></span>
            Room <%= doctor.get("room").isJsonNull() ? "-" : Html.escape(doctor.get("room").getAsString()) %>
            &middot; Fee <%= Html.money(doctor.get("consultation_fee").getAsDouble()) %>
        </p>

        <form class="filter" method="get" action="slots">
            <input type="hidden" name="doctor_id" value="<%= doctorId %>">
            <label for="date">Date</label>
            <input id="date" name="date" type="date" value="<%= Html.escape(selectedDate) %>">
            <button type="submit">Filter</button>
            <% if (!selectedDate.isEmpty()) { %>
                <a class="clear" href="slots?doctor_id=<%= doctorId %>">Show all dates</a>
            <% } %>
        </form>

        <% if (slotsByDate.isEmpty()) { %>
            <p class="empty">
                No available slots<%= selectedDate.isEmpty() ? "" : " on " + Html.escape(selectedDate) %>.
            </p>
        <% } else { for (Map.Entry<String, List<JsonObject>> day : slotsByDate.entrySet()) { %>
            <section class="day">
                <h2><%= Html.escape(day.getKey()) %></h2>
                <div class="slot-row">
                <% for (JsonObject slot : day.getValue()) { %>
                    <a class="slot" title="Book this slot"
                       href="book?doctor_id=<%= doctorId %>&amp;slot_id=<%= slot.get("slot_id").getAsInt() %>">
                        <%= Html.escape(slot.get("start_time").getAsString()) %>
                    </a>
                <% } %>
                </div>
            </section>
        <% } } %>
    <% } %>
</main>
</body>
</html>
