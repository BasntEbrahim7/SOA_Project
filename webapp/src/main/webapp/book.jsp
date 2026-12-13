<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="com.google.gson.JsonObject, medibook.Config, medibook.Html" %>
<%!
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
    // Opened directly (not through QuoteServlet)? Send the browser to the doctor list.
    if (!Boolean.TRUE.equals(request.getAttribute("bookingPage"))) {
        response.sendRedirect(ctx + "/doctors");
        return;
    }
    JsonObject doctor = (JsonObject) request.getAttribute("doctor");
    JsonObject slot = (JsonObject) request.getAttribute("slot");
    JsonObject quote = (JsonObject) request.getAttribute("quote");
    Integer doctorId = (Integer) request.getAttribute("doctorId");
    Integer slotId = (Integer) request.getAttribute("slotId");
    String error = (String) request.getAttribute("error");

    String plan = text(quote, "insurance_plan");
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Book an appointment - <%= Html.escape(Config.CLINIC_NAME) %></title>
</head>
<body>
<%@ include file="header.jspf" %>
<main>
    <p class="back"><a href="<%= ctx %>/doctors">&larr; Back to doctors</a></p>

    <% if (error != null || doctor == null || slot == null || quote == null) { %>
        <h1>Book an appointment</h1>
        <p class="error"><%= Html.escape(error != null ? error : Config.UNAVAILABLE_MESSAGE) %></p>
        <div class="bk-actions">
            <% if (doctorId != null && doctorId > 0) { %>
                <a class="bk-btn" href="<%= ctx %>/slots?doctor_id=<%= doctorId %>">Choose another slot</a>
            <% } %>
            <a class="bk-btn alt" href="<%= ctx %>/doctors">Back to doctors</a>
        </div>
    <% } else { %>
        <div class="bk-card">
            <h1>Review your booking</h1>

            <div class="bk-summary">
                <p><strong><%= Html.escape(text(doctor, "name")) %></strong>
                   <span class="tag"><%= Html.escape(text(doctor, "specialty")) %></span></p>
                <p>Room <%= Html.escape(text(doctor, "room")) %></p>
                <p>Date: <%= Html.escape(text(slot, "slot_date")) %> at <%= Html.escape(text(slot, "start_time")) %></p>
            </div>

            <h2>Price</h2>
            <table class="bk-table">
                <tr>
                    <td>Consultation fee</td>
                    <td><%= Html.money(number(quote, "consultation_fee")) %></td>
                </tr>
                <tr>
                    <td>Loyalty discount</td>
                    <td><%= Html.money(-number(quote, "loyalty_discount")) %></td>
                </tr>
                <tr>
                    <td><%= "-".equals(plan) ? "Insurance (no plan)" : "Insurance covers (" + Html.escape(plan) + ")" %></td>
                    <td><%= Html.money(-number(quote, "insurance_covered")) %></td>
                </tr>
                <tr>
                    <td>Booking fee</td>
                    <td><%= Html.money(number(quote, "booking_fee")) %></td>
                </tr>
                <tr class="bk-total">
                    <td>Total to pay</td>
                    <td><%= Html.money(number(quote, "total")) %></td>
                </tr>
            </table>

            <form class="bk-form" method="post" action="confirm">
                <input type="hidden" name="doctor_id" value="<%= doctorId %>">
                <input type="hidden" name="slot_id" value="<%= slotId %>">

                <label for="reason">Reason for the visit (optional)</label>
                <textarea id="reason" name="reason" maxlength="255"></textarea>

                <button type="submit">Confirm booking</button>
            </form>
        </div>
    <% } %>
</main>
</body>
</html>
