"use client";
import { useRef, useState } from "react";
import { BOOKING_URL } from "../lib/content";
import EnquiryForm from "./EnquiryForm";

// Existing clients go straight to the calendar. New people answer the discovery questions first,
// which creates their pipeline row, then the thank you screen offers the calendar.
export default function BookingGate() {
  const [choice, setChoice] = useState<"new" | null>(null);
  const formRef = useRef<HTMLDivElement>(null);
  return (
    <div id="book" style={{ scrollMarginTop: 100 }}>
      <div className="card featured">
        <h2 className="h3-style">Book a 20 minute chat</h2>
        <p style={{ fontWeight: 600 }}>Have we worked together before?</p>
        <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
          <div style={{ flex: "1 1 240px" }}>
            <a className="btn btn-primary" href={BOOKING_URL} target="_blank" rel="noopener noreferrer">Yes, I&apos;m an existing client<span className="sr-only"> (opens in a new tab)</span></a>
            <p style={{ margin: "8px 0 0", fontSize: "0.95em" }}>Pick a time that suits.</p>
          </div>
          <div style={{ flex: "1 1 240px" }}>
            <button
              type="button"
              className="btn btn-primary"
              aria-expanded={choice === "new"}
              onClick={() => { setChoice("new"); setTimeout(() => formRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50); }}
            >No, I&apos;m new here</button>
            <p style={{ margin: "8px 0 0", fontSize: "0.95em" }}>A few quick questions first, so the call is useful. About 3 minutes.</p>
          </div>
        </div>
      </div>
      {choice === "new" ? <div ref={formRef} style={{ marginTop: 24, scrollMarginTop: 100 }}><EnquiryForm /></div> : null}
    </div>
  );
}
