<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect(request.getContextPath() + "/login.jsp");
        return;
    }

    if (request.getAttribute("doctors") == null) {
        response.sendRedirect(request.getContextPath() + "/doctors");
        return;
    }
    List doctors = (List) request.getAttribute("doctors");
    String selectedSpecialty = (String) request.getAttribute("selectedSpecialty");
    String patientName = (String) session.getAttribute("patient_name");
%>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook - Doctors</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background: #f7f9fc; }
        .nav { display: flex; justify-content: space-between; background: #1e3a8a; color: white; padding: 15px 25px; border-radius: 8px; }
        .nav a { color: white; margin-left: 15px; text-decoration: none; font-weight: bold; }
        .filter { margin: 20px 0; }
        table { width: 100%; border-collapse: collapse; background: white; }
        th, td { padding: 12px; border: 1px solid #ddd; text-align: left; }
        th { background: #2563eb; color: white; }
        .btn { background: #16a34a; color: white; padding: 6px 12px; text-decoration: none; border-radius: 4px; }
    </style>
</head>
<body>
<div class="nav">
    <div><strong>MediBook-9 Clinic System</strong></div>
    <div>
        <% if (patientName != null) { %>
            <span>Welcome, <%= com.medibook.util.Html.esc(patientName) %></span>
            <a href="myappointments">My appointments</a>
            <a href="dashboard">Doctor dashboard</a>
        <% } else { %>
            <a href="login.jsp">Login</a>
            <a href="register.jsp">Register</a>
        <% } %>
    </div>
</div>

<h2>Available Doctors</h2>

<form class="filter" method="get" action="doctors">
    <label for="specialty">Filter by Specialty:</label>
    <select name="specialty" id="specialty" onchange="this.form.submit()">
        <option value="">All Specialties</option>
        <option value="Cardiology" <%= "Cardiology".equals(selectedSpecialty) ? "selected" : "" %>>Cardiology</option>
        <option value="Dentistry" <%= "Dentistry".equals(selectedSpecialty) ? "selected" : "" %>>Dentistry</option>
        <option value="Dermatology" <%= "Dermatology".equals(selectedSpecialty) ? "selected" : "" %>>Dermatology</option>
        <option value="ENT" <%= "ENT".equals(selectedSpecialty) ? "selected" : "" %>>ENT</option>
        <option value="Pediatrics" <%= "Pediatrics".equals(selectedSpecialty) ? "selected" : "" %>>Pediatrics</option>
    </select>
</form>

<table>
    <tr>
        <th>Name</th>
        <th>Specialty</th>
        <th>Consultation Fee (EGP)</th>
        <th>Action</th>
    </tr>
    <% for (Object obj : doctors) {
        Map doc = (Map) obj;
        int id = ((Double) doc.get("doctor_id")).intValue();
    %>
    <tr>
        <td><%= doc.get("name") %></td>
        <td><%= doc.get("specialty") %></td>
        <td><%= String.format("%.2f EGP", ((Number) doc.get("consultation_fee")).doubleValue()) %></td>
        <td><a class="btn" href="slots?doctor_id=<%= id %>">View Available Slots</a></td>
    </tr>
    <% } %>
</table>
</body>
</html>