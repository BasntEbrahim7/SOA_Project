<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="medibook.Config, medibook.Html" %>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Log in - <%= Html.escape(Config.CLINIC_NAME) %></title>
</head>
<body>
<%@ include file="header.jspf" %>
<main class="narrow">
    <h1>Log in</h1>

    <% if (request.getParameter("registered") != null) { %>
        <p class="notice">Your account is ready. Log in to continue.</p>
    <% } %>
    <% if (request.getAttribute("error") != null) { %>
        <p class="error"><%= Html.escape((String) request.getAttribute("error")) %></p>
    <% } %>

    <form method="post" action="login">
        <label for="email">Email</label>
        <input id="email" name="email" type="email" required
               value="<%= Html.escape((String) request.getAttribute("email")) %>">

        <label for="password">Password</label>
        <input id="password" name="password" type="password" required>

        <button type="submit">Log in</button>
    </form>

    <p class="alt">New here? <a href="register.jsp">Create an account</a></p>
</main>
</body>
</html>
