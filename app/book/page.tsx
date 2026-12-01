import type { Metadata } from "next";
import { BOOKING_URL, BOOKING_EMBED_URL, PHONE, PHONE_HREF } from "../lib/content";
import BookTracker from "../components/BookTracker";

// The booking step. Kept out of search results and the sitemap: it is a funnel page, not content.
export const metadata: Metadata = {
  title: "Book a 20 minute chat",
  description: "Pick a time for a 20 minute chat with Mitch Harris. No slides, no hard sell.",
  robots: { index: false, follow: true },
  alternates: { canonical: "/book/" },
};

export default function Book() {
  return (
    <>
      <section className="hero">
        <div className="container">
          <span className="eyebrow">Book a chat</span>
          <h1>Pick a time that suits.</h1>
          <p className="lead" style={{ marginTop: 24 }}>20 minutes, no slides, no hard sell. You tell me what&apos;s not working, and I tell you straight whether I can help.</p>
        </div>
      </section>

      <section className="section-tight">
        <div className="container">
          <iframe className="book-embed" src={BOOKING_EMBED_URL} title="Book a 20 minute chat with Mitch Harris" scrolling="yes" />
          <p className="muted small" style={{ marginTop: 20 }}>
            Calendar not loading? <a href={BOOKING_URL} target="_blank" rel="noopener noreferrer">Open the booking page in a new tab<span className="sr-only"> (opens in a new tab)</span></a>, or call <a href={PHONE_HREF}>{PHONE}</a>.
          </p>
          <BookTracker />
        </div>
      </section>
    </>
  );
}
