import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { offers, aud, SITE_URL, EMAIL, PHONE, PHONE_HREF } from "../../lib/content";
import { pageMeta } from "../../lib/seo";
import JsonLd from "../../components/JsonLd";
import CtaBand from "../../components/CtaBand";
import EnquiryForm from "../../components/EnquiryForm";

export function generateStaticParams() {
  return offers.map((o) => ({ slug: o.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const o = offers.find((x) => x.slug === slug);
  return o ? pageMeta(`/automation/${o.slug}`, `${o.name}: Fixed Price`, `Fixed price ${aud(o.price)} plus GST, built in Power Automate and live in ${o.weeks} weeks. ${o.headline}`.slice(0, 160)) : {};
}

export default async function OfferPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const o = offers.find((x) => x.slug === slug);
  if (!o) notFound();
  const others = offers.filter((x) => x.slug !== o.slug);
  const url = `${SITE_URL}/automation/${o.slug}/`;
  const ld = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "Service",
        name: o.name,
        serviceType: "Business process automation",
        description: `${o.problem} ${o.fixes}`,
        url,
        provider: { "@id": `${SITE_URL}/#organization` },
        areaServed: { "@type": "Country", name: "Australia" },
        offers: {
          "@type": "Offer",
          url,
          price: o.price,
          priceCurrency: "AUD",
          priceSpecification: { "@type": "PriceSpecification", price: o.price, priceCurrency: "AUD", valueAddedTaxIncluded: false },
          description: `Fixed price, live in ${o.weeks} weeks. Optional care plan ${aud(o.carePlan)} plus GST a month.`,
        },
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Home", item: SITE_URL },
          { "@type": "ListItem", position: 2, name: "Automation builds", item: `${SITE_URL}/automation/` },
          { "@type": "ListItem", position: 3, name: o.name, item: url },
        ],
      },
    ],
  };
  return (
    <>
      <JsonLd data={ld} />
      <section className="hero">
        <div className="container">
          <span className="eyebrow">{o.name}</span>
          <h1>{o.headline}</h1>
          <p className="lead" style={{ marginTop: 24 }}>{o.problem}</p>
          <p className="serif">{o.fixes}</p>
          <div className="btn-row">
            <a className="btn btn-primary" href="#details">Book a 20 minute chat</a>
            <a className="text-link" href={PHONE_HREF}>Or call {PHONE}</a>
          </div>
          <ul className="hero-facts" aria-label="At a glance">
            <li><strong>{aud(o.price)} + GST</strong><span>Fixed price, agreed before I start</span></li>
            <li><strong>Live in {o.weeks} weeks</strong><span>Day {o.goLiveDay} from kickoff</span></li>
            <li><strong>Your systems</strong><span>Built on what you already pay for</span></li>
          </ul>
        </div>
      </section>

      <section className="section">
        <div className="container split">
          <div>
            <h2>What I build</h2>
            <ul className="checks">
              {o.included.map((i) => <li key={i}>{i}</li>)}
              <li>A 45 minute handover with a recorded walkthrough and a one page how to guide</li>
              <li>14 days of support after go live</li>
              <li>A results report 30 days after go live</li>
            </ul>
          </div>
          <div>
            <div className="card featured" style={{ marginBottom: 24 }}>
              <span className="eyebrow">Fixed price</span>
              <div className="price-tag" style={{ marginTop: 0 }}>{aud(o.price)} <span className="small muted">+ GST</span></div>
              <p style={{ marginTop: 16 }}>Live in {o.weeks} weeks (day {o.goLiveDay} from kickoff). Optional care plan {aud(o.carePlan)} + GST a month after that.</p>
              <p className="muted small" style={{ marginBottom: 0 }}>50% deposit to book your start date once you accept the proposal, 50% on go live.</p>
            </div>
            <h3>What we measure</h3>
            <p className="muted">{o.measure}. We record it before I start and check it again 30 days after go live.</p>
            <h3 style={{ marginTop: 24 }}>Not included</h3>
            <ul className="crosses">
              {o.excluded.map((e) => <li key={e}>{e}</li>)}
            </ul>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container split">
          <div>
            <h2>Book a 20 minute chat</h2>
            <p>20 minutes, no slides, no hard sell. You tell me how {o.name.toLowerCase()} works in your business today, and I tell you straight whether this build fits. If it doesn&apos;t, I&apos;ll say so.</p>
            <ol className="next-steps">
              <li><strong>Your details.</strong> A few quick answers, under a minute.</li>
              <li><strong>Pick a time.</strong> My calendar opens straight after.</li>
              <li><strong>We talk.</strong> 20 minutes on what&apos;s slowing you down.</li>
            </ol>
            <p className="muted small">Prefer to talk now? Call <a href={PHONE_HREF}>{PHONE}</a> or email <a href={`mailto:${EMAIL}`}>{EMAIL}</a>.</p>
          </div>
          <div id="details" className="card featured">
            <h3>Your details, then pick a time</h3>
            <EnquiryForm firstFix={o.name} />
          </div>
        </div>
      </section>

      <section className="section dots">
        <div className="container">
          <h2>How it runs</h2>
          <div className="steps">
            <div className="step"><h3>Kickoff</h3><p>A 60 minute call, system access, and the baseline number recorded.</p></div>
            <div className="step"><h3>Build</h3><p>I build and test it on your systems while you keep running the business.</p></div>
            <div className="step"><h3>Test</h3><p>You try it with real examples, I fix anything that needs it.</p></div>
            <div className="step"><h3>Go live</h3><p>Switched on, with a handover session and 14 days of support.</p></div>
            <div className="step"><h3>Day 30</h3><p>Before and after numbers, so you can see what changed.</p></div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <h2>Other fixes</h2>
          <div className="grid grid-2">
            {others.map((x) => (
              <Link key={x.slug} href={`/automation/${x.slug}`} className="card">
                <h3>{x.name}</h3>
                <p className="muted" style={{ marginBottom: 0 }}>{x.fixes}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>
      <CtaBand href="#details" />
    </>
  );
}
