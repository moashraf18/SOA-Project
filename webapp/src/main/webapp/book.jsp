<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*" %>
<%
    if (session.getAttribute("patient_id") == null) {
        response.sendRedirect(request.getContextPath() + "/login.jsp");
        return;
    }

    Map doctor = (Map) request.getAttribute("doctor");
    Map slot   = (Map) request.getAttribute("slot");
    Map quote  = (Map) request.getAttribute("quote");

    if (doctor == null || slot == null || quote == null) {
        response.sendRedirect(request.getContextPath() + "/doctors");
        return;
    }

    int doctorId = ((Number) doctor.get("doctor_id")).intValue();
    int slotId   = ((Number) slot.get("slot_id")).intValue();

    double fee       = ((Number) quote.get("consultation_fee")).doubleValue();
    double loyalty   = ((Number) quote.get("loyalty_discount")).doubleValue();
    double insurance = ((Number) quote.get("insurance_covered")).doubleValue();
    double bookingFee = ((Number) quote.get("booking_fee")).doubleValue();
    double total     = ((Number) quote.get("total")).doubleValue();

    String plan = (String) quote.get("insurance_plan");
    if (plan == null) plan = "None";
%>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook - Confirm Booking</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 30px; background: #f7f9fc; }
        .card { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; border: 1px solid #ddd; }
        table { width: 100%; border-collapse: collapse; background: white; }
        th, td { padding: 12px; border: 1px solid #ddd; text-align: left; }
        th { background: #2563eb; color: white; }
        td.amount { text-align: right; }
        tr.total td { font-weight: bold; font-size: 1.1em; background: #eff6ff; }
        a.back { display: inline-block; margin-bottom: 15px; color: #2563eb; text-decoration: none; font-weight: bold; }
        input[type=text] { width: 100%; padding: 8px; margin: 8px 0 15px; box-sizing: border-box; }
        button { background: #2563eb; color: white; border: none; padding: 12px 24px; border-radius: 6px; cursor: pointer; font-size: 1em; }
    </style>
</head>
<body>
<a class="back" href="slots?doctor_id=<%= doctorId %>">&larr; Back to slots</a>

<div class="card">
    <h2><%= doctor.get("name") %></h2>
    <p><strong>Specialty:</strong> <%= doctor.get("specialty") %> |
       <strong>Room:</strong> <%= doctor.get("room") %></p>
    <p><strong>Date:</strong> <%= slot.get("slot_date") %> |
       <strong>Time:</strong> <%= slot.get("start_time") %></p>
</div>

<div class="card">
    <h3>Price breakdown</h3>
    <table>
        <tr><th>Item</th><th>Amount</th></tr>
        <tr><td>Consultation Fee</td>
            <td class="amount"><%= String.format("%.2f EGP", fee) %></td></tr>
        <tr><td>Loyalty Discount</td>
            <td class="amount">- <%= String.format("%.2f EGP", loyalty) %></td></tr>
        <tr><td>Insurance Coverage (<%= plan %>)</td>
            <td class="amount">- <%= String.format("%.2f EGP", insurance) %></td></tr>
        <tr><td>Booking Fee</td>
            <td class="amount">+ <%= String.format("%.2f EGP", bookingFee) %></td></tr>
        <tr class="total"><td>Total to pay</td>
            <td class="amount"><%= String.format("%.2f EGP", total) %></td></tr>
    </table>
</div>

<div class="card">
    <form method="post" action="book">
        <input type="hidden" name="doctor_id" value="<%= doctorId %>">
        <input type="hidden" name="slot_id" value="<%= slotId %>">

        <label for="reason"><strong>Reason for visit</strong></label>
        <input type="text" id="reason" name="reason" maxlength="255"
               placeholder="e.g. regular check-up" required>

        <button type="submit">Confirm booking</button>
    </form>
</div>
</body>
</html>