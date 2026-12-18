<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*, com.medibook.util.Html, com.medibook.util.ServiceConfig" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect(request.getContextPath() + "/login.jsp");
        return;
    }
    if (request.getAttribute("doctors") == null) {
        response.sendRedirect(request.getContextPath() + "/dashboard");
        return;
    }
    List doctors = (List) request.getAttribute("doctors");
    List day = (List) request.getAttribute("dayAppointments");   // null until a doctor and date are chosen
    Integer selectedDoctorId = (Integer) request.getAttribute("selectedDoctorId");
    String selectedDate = (String) request.getAttribute("selectedDate");
    String flash = (String) request.getAttribute("flash");
    String patientName = (String) session.getAttribute("patient_name");
%>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook-<%= ServiceConfig.T %> - Doctor Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background: #f7f9fc; }
        .nav { display: flex; justify-content: space-between; background: #1e3a8a; color: white; padding: 15px 25px; border-radius: 8px; }
        .nav a { color: white; margin-left: 15px; text-decoration: none; font-weight: bold; }
        .card { background: white; padding: 20px; border-radius: 8px; margin: 20px 0; border: 1px solid #ddd; }
        table { width: 100%; border-collapse: collapse; background: white; }
        th, td { padding: 12px; border: 1px solid #ddd; text-align: left; }
        th { background: #2563eb; color: white; }
        .flash { background: #dcfce7; color: #166534; padding: 12px; border-radius: 6px; margin: 15px 0; }
        .CONFIRMED { color: #166534; font-weight: bold; } .COMPLETED { color: #1d4ed8; font-weight: bold; }
        .btn { background: #16a34a; color: white; border: 0; padding: 6px 12px; border-radius: 4px; font-size: 14px; cursor: pointer; }
        form.inline { display: inline; }
    </style>
</head>
<body>
<div class="nav">
    <div><strong>MediBook-<%= ServiceConfig.T %> Clinic System</strong></div>
    <div>
        <span>Welcome, <%= Html.esc(patientName) %></span>
        <a href="doctors">Doctors</a>
        <a href="myappointments">My appointments</a>
    </div>
</div>

<h2>Doctor Dashboard</h2>

<% if (flash != null) { %>
    <div class="flash"><%= Html.esc(flash) %></div>
<% } %>

<div class="card">
    <form method="get" action="dashboard">
        <label>Doctor:</label>
        <select name="doctor_id" required>
            <option value="">Choose a doctor</option>
            <% for (Object o : doctors) {
                   Map d = (Map) o;
                   int did = ((Number) d.get("doctor_id")).intValue(); %>
            <option value="<%= did %>" <%= (selectedDoctorId != null && selectedDoctorId == did) ? "selected" : "" %>>
                <%= Html.esc(d.get("name")) %> (<%= Html.esc(d.get("specialty")) %>)
            </option>
            <% } %>
        </select>
        &nbsp; <label>Date:</label>
        <input type="date" name="date" value="<%= Html.esc(selectedDate) %>" required>
        &nbsp; <button type="submit" class="btn" style="background:#2563eb;">Show appointments</button>
    </form>
</div>

<% if (day != null) { %>
    <h3>Appointments on <%= Html.esc(selectedDate) %></h3>
    <% if (day.isEmpty()) { %>
        <p>No appointments for this doctor on this date.</p>
    <% } else { %>
    <table>
        <tr><th>#</th><th>Time</th><th>Patient</th><th>Reason</th><th>Status</th><th>Action</th></tr>
        <% for (Object o : day) {
               Map a = (Map) o;
               int id = ((Number) a.get("appointment_id")).intValue();
               String status = String.valueOf(a.get("status")); %>
        <tr>
            <td><%= id %></td>
            <td><%= Html.esc(a.get("start_time")) %></td>
            <td><%= a.get("patient_name") == null ? "(unknown)" : Html.esc(a.get("patient_name")) %></td>
            <td><%= Html.esc(a.get("reason")) %></td>
            <td class="<%= Html.esc(status) %>"><%= Html.esc(status) %></td>
            <td>
                <% if ("CONFIRMED".equals(status)) { %>
                    <form class="inline" method="post" action="dashboard">
                        <input type="hidden" name="appointment_id" value="<%= id %>">
                        <input type="hidden" name="doctor_id" value="<%= selectedDoctorId %>">
                        <input type="hidden" name="date" value="<%= Html.esc(selectedDate) %>">
                        <button type="submit" class="btn">Mark completed</button>
                    </form>
                <% } else { %>
                    &mdash;
                <% } %>
            </td>
        </tr>
        <% } %>
    </table>
    <% } %>
<% } %>
</body>
</html>
