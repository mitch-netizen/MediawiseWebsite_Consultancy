import type { Metadata } from "next";
import Link from "next/link";
import { pageMeta } from "../lib/seo";
import { EMAIL, PHONE, PHONE_HREF } from "../lib/content";

export const metadata: Metadata = pageMeta("/support", "Support", "How to get help with a Mediawise Solutions build, care plan, invoice or payment.");

export default function Support() {
  return (
    <section className="section">
      <div className="container legal">
        <span className="eyebrow">Help</span>
        <h1>Support</h1>
        <p>You deal with me, Mitch, directly. There is no ticket queue.</p>

        <h2>Get in touch</h2>
        <ul>
          <li>Email <a href={`mailto:${EMAIL}`}>{EMAIL}</a></li>
          <li>Phone <a href={PHONE_HREF}>{PHONE}</a>, Monday to Friday, 9am to 5pm Queensland time</li>
        </ul>
        <p>Tell me your business name, what you expected to happen, what happened instead and when. A screenshot helps. Please never send passwords.</p>

        <h2>Help with your build</h2>
        <ul>
          <li>Every fixed price build includes 14 days of support after go live.</li>
          <li>After that, a care plan covers monitoring and small changes.</li>
          <li>Without a care plan, work is $150 an hour plus GST, and only goes ahead once you agree to it.</li>
        </ul>

        <h2>Payments and care plans</h2>
        <p>
          For a question about an invoice, deposit or care plan charge, email me. Care plans have a 3 month minimum, then you can cancel with 30 days notice by emailing me.
        </p>

        <h2>The fine print</h2>
        <p>
          See the <Link href="/terms/">terms</Link> and the <Link href="/privacy/">privacy policy</Link>.
        </p>
      </div>
    </section>
  );
}
