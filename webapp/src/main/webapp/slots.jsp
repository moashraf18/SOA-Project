<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect(request.getContextPath() + "/login.jsp");
        return;
    }

    Map doctor = (Map) request.getAttribute("doctor");
    List slots = (List) request.getAttribute("slots");
    String selectedDate = (String) request.getAttribute("selectedDate");
    int doctorId = ((Double) doctor.get("doctor_id")).intValue();
%>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook - Available Slots</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background: #f7f9fc; }
        .card { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #ddd; }
        table { width: 100%; border-collapse: collapse; background: white; }
        th, td { padding: 12px; border: 1px solid #ddd; text-align: left; }
        th { background: #2563eb; color: white; }
        a.back { display: inline-block; margin-bottom: 15px; color: #2563eb; text-decoration: none; font-weight: bold; }
    </style>
</head>
<body>
<a class="back" href="doctors">&larr; Back to Doctors</a>

<div class="card">
    <h2><%= doctor.get("name") %></h2>
    <p><strong>Specialty:</strong> <%= doctor.get("specialty") %> | <strong>Fee:</strong> <%= String.format("%.2f EGP", ((Number) doctor.get("consultation_fee")).doubleValue()) %></p>
</div>

<form method="get" action="slots" style="margin-bottom: 15px;">
    <input type="hidden" name="doctor_id" value="<%= doctorId %>">
    <label>Filter by Date (YYYY-MM-DD):</label>
    <input type="date" name="date" value="<%= selectedDate %>">
    <button type="submit">Filter</button>
    <a href="slots?doctor_id=<%= doctorId %>">Reset</a>
</form>

<%
    Map<String, List<Map>> byDate = new LinkedHashMap<>();
    if (slots != null) {
        for (Object obj : slots) {
            Map slot = (Map) obj;
            String d = String.valueOf(slot.get("slot_date"));
            byDate.computeIfAbsent(d, k -> new ArrayList<>()).add(slot);
        }
    }
    if (byDate.isEmpty()) {
%>
<p>No available slots found.</p>
<% } else {
    for (Map.Entry<String, List<Map>> e : byDate.entrySet()) { %>
<h3><%= e.getKey() %></h3>
<table>
    <tr>
        <th>Slot ID</th>
        <th>Start Time</th>
        <th>Status</th>
        <th>Action</th>
    </tr>
    <% for (Map slot : e.getValue()) { %>
    <tr>
        <td><%= ((Number) slot.get("slot_id")).intValue() %></td>
        <td><%= slot.get("start_time") %></td>
        <td style="color: green; font-weight: bold;"><%= slot.get("status") %></td>
        <td><a href="quote?doctor_id=<%= doctorId %>&slot_id=<%= ((Number) slot.get("slot_id")).intValue() %>"
               style="background:#2563eb;color:white;padding:6px 14px;border-radius:6px;text-decoration:none;">Book</a></td>
    </tr>
    <% } %>
</table>
<br>
<% } } %>
</body>
</html>