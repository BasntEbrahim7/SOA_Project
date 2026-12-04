<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="medibook.Config, medibook.Html" %>
<%
    String plan = (String) request.getAttribute("plan");
    if (plan == null) plan = "";
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Create account - <%= Html.escape(Config.CLINIC_NAME) %></title>
</head>
<body>
<%@ include file="header.jspf" %>
<main class="narrow">
    <h1>Create your account</h1>

    <% if (request.getAttribute("error") != null) { %>
        <p class="error"><%= Html.escape((String) request.getAttribute("error")) %></p>
    <% } %>

    <form method="post" action="register">
        <label for="name">Full name</label>
        <input id="name" name="name" type="text" required
               value="<%= Html.escape((String) request.getAttribute("name")) %>">

        <label for="email">Email</label>
        <input id="email" name="email" type="email" required
               value="<%= Html.escape((String) request.getAttribute("email")) %>">

        <label for="phone">Phone (11 digits, starts with 01)</label>
        <input id="phone" name="phone" type="text" required pattern="01[0-9]{9}" maxlength="11"
               value="<%= Html.escape((String) request.getAttribute("phone")) %>">

        <label for="password">Password (at least 6 characters)</label>
        <input id="password" name="password" type="password" required minlength="6">

        <label for="plan">Insurance plan</label>
        <select id="plan" name="insurance_plan_code">
            <option value=""      <%= plan.isEmpty()        ? "selected" : "" %>>None</option>
            <option value="BASIC" <%= plan.equals("BASIC")  ? "selected" : "" %>>Basic Health (BASIC)</option>
            <option value="GOLD"  <%= plan.equals("GOLD")   ? "selected" : "" %>>Gold Care (GOLD)</option>
            <option value="STAFF" <%= plan.equals("STAFF")  ? "selected" : "" %>>University Staff (STAFF)</option>
        </select>

        <button type="submit">Create account</button>
    </form>

    <p class="alt">Already registered? <a href="login.jsp">Log in</a></p>
</main>
</body>
</html>
