"use client";
import { useState } from "react";
import BookingCalendar from "./BookingCalendar";
import EnquiryForm from "./EnquiryForm";

// 1 Jan 2027: booking first. The calendar shows straight away and its own form asks the pre-call questions,
// so nobody types their details twice. The short enquiry form stays for people who aren't ready to book.
export default function BookingGate({ id = "book", title = "Book a 20 minute chat", intro, firstFix }: { id?: string; title?: string; intro?: string; firstFix?: string }) {
  const [message, setMessage] = useState(false);
  return (
    <div id={id} className="card featured booking-card" style={{ scrollMarginTop: 100 }}>
      <h2 className="h3-style">{title}</h2>
      <p className="muted" style={{ marginBottom: 20 }}>{intro || "Pick a time that suits. It asks a few quick questions as you book, so we can spend the 20 minutes on what matters to you."}</p>
      <div className="booking-frame">
        <BookingCalendar />
      </div>
      <div className="gate-message">
        {message ? (
          <>
            <h3 className="h3-style" style={{ marginTop: 0 }}>Send a message instead</h3>
            <p className="muted">Not ready to book? Tell me a little about the business and I&apos;ll get back to you within one business day.</p>
            <EnquiryForm firstFix={firstFix} />
          </>
        ) : (
          <p className="gate-existing">
            Not ready to book?{" "}
            <button type="button" className="link-button" onClick={() => setMessage(true)}>Send a message instead</button>
          </p>
        )}
      </div>
    </div>
  );
}
