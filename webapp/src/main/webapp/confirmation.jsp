<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*, com.medibook.util.Html, com.medibook.util.ServiceConfig" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect(request.getContextPath() + "/login.jsp");
        return;
    }

    Map booking = (Map) session.getAttribute("lastBooking");
    if (booking == null) {
        response.sendRedirect(request.getContextPath() + "/doctors");
        return;
    }

    Map doctor  = (Map) booking.get("doctor");
    Map slot    = (Map) booking.get("slot");
    Map invoice = (Map) booking.get("invoice");

    int appointmentId = ((Number) booking.get("appointment_id")).intValue();
    double total      = ((Number) invoice.get("total")).doubleValue();
    double insurance  = ((Number) invoice.get("insurance_covered")).doubleValue();
    double bookingFee = ((Number) invoice.get("booking_fee")).doubleValue();

    boolean notificationSent = "SENT".equals(String.valueOf(booking.get("notification")));
%>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook-<%= ServiceConfig.T %> - Booking Confirmed</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background: #f7f9fc; }
        .card { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #ddd; max-width: 600px; }
        h2 { color: #16a34a; margin-top: 0; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 10px; border-bottom: 1px solid #eee; text-align: left; }
        th { width: 40%; color: #555; }
        tr.total td, tr.total th { font-size: 1.15em; font-weight: bold; color: #111; }
        .ok { color: #166534; background: #dcfce7; padding: 10px; border-radius: 6px; }
        .warn { color: #92400e; background: #fef3c7; padding: 10px; border-radius: 6px; }
        a { color: #2563eb; text-decoration: none; font-weight: bold; }
    </style>
</head>
<body>
<div class="card">
    <h2>Appointment confirmed</h2>
    <table>
        <tr><th>Appointment number</th><td>#<%= appointmentId %></td></tr>
        <tr><th>Doctor</th><td><%= Html.esc(doctor.get("name")) %></td></tr>
        <tr><th>Room</th><td><%= Html.esc(doctor.get("room")) %></td></tr>
        <tr><th>Date</th><td><%= Html.esc(slot.get("slot_date")) %></td></tr>
        <tr><th>Time</th><td><%= Html.esc(slot.get("start_time")) %></td></tr>
        <tr><th>Status</th><td><%= Html.esc(booking.get("status")) %></td></tr>
        <tr><th>Insurance covered</th><td><%= String.format("%.2f EGP", insurance) %></td></tr>
        <tr><th>Booking fee</th><td><%= String.format("%.2f EGP", bookingFee) %></td></tr>
        <tr class="total"><th>Total to pay</th><td><%= String.format("%.2f EGP", total) %></td></tr>
    </table>
</div>

<div class="card">
    <% if (notificationSent) { %>
        <div class="ok">A confirmation email and SMS were sent to you.</div>
    <% } else { %>
        <div class="warn">Your booking is confirmed, but the confirmation message could not be sent.</div>
    <% } %>
</div>

<a href="myappointments">My appointments</a> &nbsp;|&nbsp; <a href="doctors">&larr; Back to doctors</a>
</body>
</html>
