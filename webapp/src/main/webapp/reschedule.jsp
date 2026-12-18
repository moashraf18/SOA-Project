<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*, com.medibook.util.Html, com.medibook.util.ServiceConfig" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect(request.getContextPath() + "/login.jsp");
        return;
    }
    Map appointment = (Map) request.getAttribute("appointment");
    if (appointment == null) {
        response.sendRedirect(request.getContextPath() + "/myappointments");
        return;
    }
    Map doctor = (Map) request.getAttribute("doctor");
    Map currentSlot = (Map) request.getAttribute("currentSlot");
    List slots = (List) request.getAttribute("slots");
    int appointmentId = ((Number) appointment.get("appointment_id")).intValue();
%>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook-<%= ServiceConfig.T %> - Reschedule</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background: #f7f9fc; }
        .card { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #ddd; max-width: 700px; }
        table { width: 100%; border-collapse: collapse; background: white; }
        th, td { padding: 10px; border: 1px solid #ddd; text-align: left; }
        th { background: #2563eb; color: white; }
        button { background: #d97706; color: white; border: 0; padding: 10px 18px; border-radius: 4px; font-size: 15px; cursor: pointer; }
        a { color: #2563eb; text-decoration: none; font-weight: bold; }
    </style>
</head>
<body>
<a href="myappointments">&larr; Back to my appointments</a>

<div class="card">
    <h2>Reschedule appointment #<%= appointmentId %></h2>
    <p><strong>Doctor:</strong> <%= Html.esc(doctor.get("name")) %> (<%= Html.esc(doctor.get("specialty")) %>), room <%= Html.esc(doctor.get("room")) %></p>
    <% if (currentSlot != null) { %>
        <p><strong>Current slot:</strong> <%= Html.esc(currentSlot.get("slot_date")) %> at <%= Html.esc(currentSlot.get("start_time")) %></p>
    <% } %>
    <p>The price does not change, because the doctor stays the same.</p>
</div>

<% if (slots.isEmpty()) { %>
    <p>This doctor has no other free slots right now.</p>
<% } else { %>
<form method="post" action="reschedule">
    <input type="hidden" name="appointment_id" value="<%= appointmentId %>">
    <table>
        <tr><th></th><th>Date</th><th>Time</th></tr>
        <% boolean first = true;
           for (Object o : slots) {
               Map s = (Map) o;
               int sid = ((Number) s.get("slot_id")).intValue(); %>
        <tr>
            <td><input type="radio" name="new_slot_id" value="<%= sid %>" <%= first ? "checked" : "" %>></td>
            <td><%= Html.esc(s.get("slot_date")) %></td>
            <td><%= Html.esc(s.get("start_time")) %></td>
        </tr>
        <% first = false; } %>
    </table>
    <p><button type="submit">Move appointment to the selected slot</button></p>
</form>
<% } %>
</body>
</html>
