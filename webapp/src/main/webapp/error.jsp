<%@ page contentType="text/html;charset=UTF-8" language="java" isErrorPage="true" %>
<%
    String msg = (String) request.getAttribute("errorMessage");
    if (msg == null) msg = "An unexpected error occurred while processing your request.";
%>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook - Error</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 50px; background: #fef2f2; }
        .box { max-width: 500px; margin: auto; background: white; padding: 25px; border: 1px solid #f87171; border-radius: 8px; }
        h2 { color: #dc2626; }
        a { color: #2563eb; text-decoration: none; font-weight: bold; }
    </style>
</head>
<body>
<div class="box">
    <h2>Service Error</h2>
    <p><%= com.medibook.util.Html.esc(msg) %></p>
    <a href="doctors">&larr; Return to Home</a>
</div>
</body>
</html>