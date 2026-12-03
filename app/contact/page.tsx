import type { Metadata } from "next";
import { pageMeta } from "../lib/seo";
import { EMAIL, PHONE, PHONE_HREF } from "../lib/content";
import BookingGate from "../components/BookingGate";

export const metadata: Metadata = pageMeta("/contact", "Contact Mitch Harris", "Book a 20 minute chat or send an enquiry to Mediawise Solutions. In person around Gladstone and Rockhampton, online Australia wide. Phone 0409 265 711.");

export default function Contact() {
  return (
    <>
      <section className="hero" style={{ paddingBottom: 48 }}>
        <div className="container">
          <span className="eyebrow">Contact</span>
          <h1>Tell me what&apos;s eating your week.</h1>
          <p className="lead">Book a 20 minute chat below. New here? A few quick questions first and we&apos;ll make the call count.</p>
        </div>
      </section>
      <section className="section">
        <div className="container split">
          <div>
            <BookingGate />
          </div>
          <div>
            <div className="card">
              <h2 className="h3-style">Direct</h2>
              <p style={{ marginBottom: 8 }}><a href={`mailto:${EMAIL}`}>{EMAIL}</a></p>
              <p style={{ marginBottom: 0 }}><a href={PHONE_HREF}>{PHONE}</a></p>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
