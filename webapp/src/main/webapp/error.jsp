<%@ page contentType="text/html;charset=UTF-8" language="java" isErrorPage="true" %>
<%@ page import="medibook.Config, medibook.Html" %>
<%
    String ctx = request.getContextPath();
    String error = (String) request.getAttribute("error");
    if (error == null || error.isEmpty()) {
        error = Config.UNAVAILABLE_MESSAGE;
    }
%>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Something went wrong - <%= Html.escape(Config.CLINIC_NAME) %></title>
</head>
<body>
<%@ include file="header.jspf" %>
<main>
    <h1>Something went wrong</h1>
    <p class="error"><%= Html.escape(error) %></p>
    <div class="bk-actions">
        <a class="bk-btn" href="<%= ctx %>/my-appointments">My appointments</a>
        <a class="bk-btn alt" href="<%= ctx %>/doctors">Back to doctors</a>
    </div>
</main>
</body>
</html>