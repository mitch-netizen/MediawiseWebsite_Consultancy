import type { Metadata } from "next";
import Link from "next/link";
import { pageMeta } from "../lib/seo";
import { ABN, EMAIL } from "../lib/content";

export const metadata: Metadata = pageMeta("/terms", "Terms", "Terms for using the Mediawise Solutions website and for the fixed price automation builds, payments and care plans.");

export default function Terms() {
  return (
    <section className="section">
      <div className="container legal">
        <span className="eyebrow">Legal</span>
        <h1>Terms</h1>
        <p className="muted">Last updated 30 November 2026.</p>
        <p>
          These terms cover this website and the standard terms for the fixed price automation builds. Mediawise Solutions (ABN {ABN}) is run by Mitch Harris. Marketing, sales and leadership work is bespoke and is covered by its own written proposal.
        </p>

        <h2>Written agreement comes first</h2>
        <p>
          Every project starts with a written proposal or agreement that you accept before work begins. If anything on this page conflicts with that agreement, the agreement wins.
        </p>

        <h2>Prices and payment</h2>
        <ul>
          <li>All prices are in Australian dollars and exclude GST, which is added at checkout and on invoices.</li>
          <li>A deposit books your start date. For a single build it is 50%, with the balance due when the build goes live. Bundles over $5,000 are 40% to book, 30% at build complete and 30% on go live. See <Link href="/pricing/">pricing</Link>.</li>
          <li>Deposits are paid by card through Stripe. The balance is invoiced through Xero.</li>
          <li>Work outside the agreed scope is $150 an hour plus GST, and only goes ahead once you agree to it.</li>
        </ul>

        <h2>What a fixed price build includes</h2>
        <p>
          Each build page lists what is included and what is not. The scope and price are fixed for what is listed. Builds are done on the Microsoft 365 and other software you already pay for, set up in your name, and you own them. Subscriptions and third party fees (for example, SMS charges) are paid by you.
        </p>
        <ul>
          <li>A handover walkthrough and 14 days of support after go live.</li>
          <li>A results report 30 days after go live, using the before and after numbers we record. Results depend on your business, your data and how the system is used, so I cannot promise a specific outcome.</li>
        </ul>

        <h2>What I need from you</h2>
        <p>
          Timely access to your systems, accurate information and decisions when I ask for them. Delays on your side can move the go live date.
        </p>

        <h2>Care plans</h2>
        <p>
          A care plan is an optional monthly subscription that covers monitoring and small changes to your build. There is a 3 month minimum, then it continues month to month and you can cancel with 30 days notice.
        </p>

        <h2>Confidentiality and your data</h2>
        <p>
          I keep your business information confidential and use it only to do the work. How I handle personal information is set out in the <Link href="/privacy/">privacy policy</Link>.
        </p>

        <h2>Liability</h2>
        <p>
          Nothing here limits your rights under the Australian Consumer Law. Beyond those rights, and to the extent the law allows, my liability for any claim is limited to the fees you paid for the work in question, and I am not liable for indirect or consequential loss such as lost profit.
        </p>

        <h2>This website</h2>
        <p>
          The content here is general information, not professional advice for your situation. The words, logo and design belong to Mediawise Solutions. Links to other sites are provided for convenience, and I am not responsible for their content.
        </p>

        <h2>Governing law</h2>
        <p>These terms are governed by the laws of Queensland, Australia.</p>

        <h2>Questions</h2>
        <p>Email <a href={`mailto:${EMAIL}`}>{EMAIL}</a>.</p>
      </div>
    </section>
  );
}
