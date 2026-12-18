package com.medibook.servlet;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;

/** Moves the one-time "flash" message from the session to the request. */
final class HttpSessionFlash {
    private HttpSessionFlash() {}

    static void moveToRequest(HttpServletRequest req) {
        HttpSession session = req.getSession(false);
        if (session == null) return;
        Object message = session.getAttribute("flash");
        if (message != null) {
            req.setAttribute("flash", message);
            session.removeAttribute("flash");
        }
    }
}
