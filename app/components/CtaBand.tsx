import { BOOK_PATH } from "../lib/content";

// href: pages that carry the enquiry form (offer pages, campaign pages) point this at "#details",
// so the button keeps people on the page instead of sending them to the contact page.
export default function CtaBand({
  title = "Let's find where it's leaking.",
  text = "20 minutes, no slides, no hard sell. Just a straight conversation about where the time and money are going.",
  href = BOOK_PATH,
}: { title?: string; text?: string; href?: string }) {
  return (
    <section className="cta-band section-tight">
      <div className="container">
        <div>
          <h2>{title}</h2>
          <p className="muted" style={{ marginTop: 12, marginBottom: 0 }}>{text}</p>
        </div>
        <a className="btn btn-primary" href={href}>Book a 20 minute chat</a>
      </div>
    </section>
  );
}
