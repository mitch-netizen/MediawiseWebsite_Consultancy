"use client";
import { useEffect } from "react";
import { track } from "../lib/track";

// Fires the lead conversion once. The enquiry form redirects here when it is submitted.
// Inside the form's frame the site header and footer are hidden so it reads as a simple confirmation.
export default function ThanksTracker() {
  useEffect(() => {
    if (window.self !== window.top) document.documentElement.classList.add("in-frame");
    let done = false;
    try { done = sessionStorage.getItem("mw_lead_sent") === "1"; } catch { /* ignore */ }
    if (done) return;
    // Give the tags a moment to load after the first paint.
    const t = setTimeout(() => {
      track("generate_lead");
      try { sessionStorage.setItem("mw_lead_sent", "1"); } catch { /* ignore */ }
    }, 800);
    return () => clearTimeout(t);
  }, []);
  return null;
}
