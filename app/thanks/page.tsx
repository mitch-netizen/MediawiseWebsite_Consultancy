import type { Metadata } from "next";
import Link from "next/link";
import { EMAIL, PHONE, PHONE_HREF, BOOKING_URL } from "../lib/content";
import ThanksTracker from "../components/ThanksTracker";

// Where the enquiry form lands after a submit. Kept out of search results and the sitemap.
export const metadata: Metadata = {
  title: "Thanks, I've got your details",
  robots: { index: false, follow: false },
  alternates: { canonical: "/thanks/" },
};

export default function Thanks() {
  return (
    <section className="section thanks">
      <div className="container" style={{ maxWidth: 720 }}>
        <span className="eyebrow">Enquiry received</span>
        <h1>Thanks, I&apos;ve got your details.</h1>
        <p className="lead">I&apos;ll reply personally, and fast. If it&apos;s urgent, call <a href={PHONE_HREF}>{PHONE}</a>.</p>
        <p>Want to skip the wait? <a href={BOOKING_URL} target="_blank" rel="noopener noreferrer">Book a 20 minute chat<span className="sr-only"> (opens in a new tab)</span></a> straight into my calendar.</p>
        <p className="muted small">Or email <a href={`mailto:${EMAIL}`}>{EMAIL}</a>. <Link href="/">Back to the home page</Link>.</p>
        <ThanksTracker />
      </div>
    </section>
  );
}
