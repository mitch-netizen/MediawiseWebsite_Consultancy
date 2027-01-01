"use client";
import { useEffect, useRef } from "react";
import { BOOKING_URL } from "../lib/content";
import { track } from "../lib/track";

// HubSpot's own embed script draws the meetings page and keeps the frame as tall as its content,
// so there is no inner scrollbar and no empty gap. Its booking form asks the pre-call questions.
const EMBED_SCRIPT = "https://static.hsappstatic.net/MeetingsEmbed/ex/MeetingsEmbedCode.js";

export function bookingUrl(p: { firstName?: string; lastName?: string; email?: string } = {}, embed = true) {
  const q = new URLSearchParams();
  if (embed) q.set("embed", "true");
  if (p.firstName) q.set("firstName", p.firstName);
  if (p.lastName) q.set("lastName", p.lastName);
  if (p.email) q.set("email", p.email);
  const s = q.toString();
  return s ? `${BOOKING_URL}?${s}` : BOOKING_URL;
}

export default function BookingCalendar(props: { firstName?: string; lastName?: string; email?: string }) {
  const box = useRef<HTMLDivElement>(null);
  const src = bookingUrl(props);

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    // A fresh copy of the script each time, so the calendar also draws after moving between pages.
    el.replaceChildren();
    const s = document.createElement("script");
    s.src = EMBED_SCRIPT;
    s.async = true;
    document.body.appendChild(s);
    // HubSpot tells the page when a booking is made; count it as a lead, like a sent enquiry.
    const onMessage = (e: MessageEvent) => {
      let host = "";
      try {
        host = new URL(e.origin).hostname;
      } catch {
        return;
      }
      if (!/(^|\.)hubspot\.com$/.test(host)) return;
      const d = e.data as { meetingBookSucceeded?: boolean } | null;
      if (d && d.meetingBookSucceeded) track("generate_lead", { method: "booking" });
    };
    window.addEventListener("message", onMessage);
    return () => {
      window.removeEventListener("message", onMessage);
      s.remove();
    };
  }, [src]);

  return (
    <>
      <div ref={box} className="meetings-iframe-container booking-calendar" data-src={src} />
      <p className="muted small" style={{ marginTop: 12, marginBottom: 0 }}>
        Calendar not showing? <a href={bookingUrl(props, false)} target="_blank" rel="noopener noreferrer">Open it here<span className="sr-only"> (opens in a new tab)</span></a> instead.
      </p>
    </>
  );
}
