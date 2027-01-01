"use client";
import { BOOKING_URL } from "../lib/content";
import EnquiryForm from "./EnquiryForm";

// Most people who land here are new, so the short enquiry form shows straight away (it creates their pipeline row,
// then the thank you screen opens the calendar). Existing clients get a quiet link straight to the calendar.
export default function BookingGate() {
  return (
    <div id="book" style={{ scrollMarginTop: 100 }}>
      <div className="card featured">
        <h2 className="h3-style">Book a 20 minute chat</h2>
        <p className="muted" style={{ marginBottom: 20 }}>A few quick answers, then pick a time that suits. Under a minute.</p>
        <EnquiryForm />
        <p className="gate-existing">
          Already a client?{" "}
          <a href={BOOKING_URL} target="_blank" rel="noopener noreferrer">Go straight to my calendar<span className="sr-only"> (opens in a new tab)</span></a>
        </p>
      </div>
    </div>
  );
}
