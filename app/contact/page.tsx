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
          <p className="lead">Book a 20 minute chat below, or call me if that&apos;s easier. No slides and no hard sell. If I&apos;m not the right person, I&apos;ll tell you.</p>
        </div>
      </section>
      <section className="section">
        <div className="container split">
          <div>
            <BookingGate />
          </div>
          <div>
            <div className="card">
              <h2 className="h3-style">Rather talk now?</h2>
              <p style={{ marginBottom: 8 }}>Call <a href={PHONE_HREF}>{PHONE}</a></p>
              <p style={{ marginBottom: 0 }}>Email <a href={`mailto:${EMAIL}`}>{EMAIL}</a></p>
            </div>
            <div className="card" style={{ marginTop: 24 }}>
              <h2 className="h3-style">What happens next</h2>
              <ol className="next-steps" style={{ margin: "8px 0 0" }}>
                <li><strong>Your details.</strong> A few quick answers.</li>
                <li><strong>Pick a time.</strong> My calendar opens straight after.</li>
                <li><strong>We talk.</strong> You tell me what&apos;s not working, and I tell you straight whether I can help.</li>
              </ol>
              <p className="muted small" style={{ marginBottom: 0 }}>In person around Gladstone and Rockhampton, online anywhere in Australia.</p>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
