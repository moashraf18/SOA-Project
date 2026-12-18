<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*, com.medibook.util.Html, com.medibook.util.ServiceConfig" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect(request.getContextPath() + "/login.jsp");
        return;
    }
    if (request.getAttribute("appointments") == null) {
        response.sendRedirect(request.getContextPath() + "/myappointments");
        return;
    }
    List appointments = (List) request.getAttribute("appointments");
    String flash = (String) request.getAttribute("flash");
    String patientName = (String) session.getAttribute("patient_name");
%>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook-<%= ServiceConfig.T %> - My Appointments</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background: #f7f9fc; }
        .nav { display: flex; justify-content: space-between; background: #1e3a8a; color: white; padding: 15px 25px; border-radius: 8px; }
        .nav a { color: white; margin-left: 15px; text-decoration: none; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; background: white; }
        th, td { padding: 12px; border: 1px solid #ddd; text-align: left; }
        th { background: #2563eb; color: white; }
        .flash { background: #dcfce7; color: #166534; padding: 12px; border-radius: 6px; margin: 15px 0; }
        .status { font-weight: bold; }
        .CONFIRMED { color: #166534; } .CANCELLED { color: #b91c1c; } .COMPLETED { color: #1d4ed8; }
        .btn { display: inline-block; padding: 6px 12px; border: 0; border-radius: 4px; color: white; text-decoration: none; font-size: 14px; cursor: pointer; }
        .cancel { background: #dc2626; } .resched { background: #d97706; }
        form.inline { display: inline; }
    </style>
</head>
<body>
<div class="nav">
    <div><strong>MediBook-<%= ServiceConfig.T %> Clinic System</strong></div>
    <div>
        <span>Welcome, <%= Html.esc(patientName) %></span>
        <a href="doctors">Doctors</a>
        <a href="dashboard">Doctor dashboard</a>
    </div>
</div>

<h2>My Appointments</h2>

<% if (flash != null) { %>
    <div class="flash"><%= Html.esc(flash) %></div>
<% } %>

<% if (appointments.isEmpty()) { %>
    <p>You have no appointments yet. <a href="doctors">Book one now</a>.</p>
<% } else { %>
<table>
    <tr>
        <th>#</th><th>Doctor</th><th>Room</th><th>Date</th><th>Time</th><th>Reason</th><th>Status</th><th>Actions</th>
    </tr>
    <% for (Object o : appointments) {
           Map a = (Map) o;
           int id = ((Number) a.get("appointment_id")).intValue();
           String status = String.valueOf(a.get("status"));
    %>
    <tr>
        <td><%= id %></td>
        <td><%= Html.esc(a.get("doctor_name")) %></td>
        <td><%= Html.esc(a.get("room")) %></td>
        <td><%= Html.esc(a.get("slot_date")) %></td>
        <td><%= Html.esc(a.get("start_time")) %></td>
        <td><%= Html.esc(a.get("reason")) %></td>
        <td class="status <%= Html.esc(status) %>"><%= Html.esc(status) %></td>
        <td>
            <% if ("CONFIRMED".equals(status)) { %>
                <form class="inline" method="post" action="cancel"
                      onsubmit="return confirm('Cancel appointment #<%= id %>?');">
                    <input type="hidden" name="appointment_id" value="<%= id %>">
                    <button type="submit" class="btn cancel">Cancel</button>
                </form>
                <a class="btn resched" href="reschedule?appointment_id=<%= id %>">Reschedule</a>
            <% } else { %>
                &mdash;
            <% } %>
        </td>
    </tr>
    <% } %>
</table>
<% } %>
</body>
</html>
