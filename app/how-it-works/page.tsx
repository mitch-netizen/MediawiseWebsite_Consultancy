import type { Metadata } from "next";
import { pageMeta } from "../lib/seo";
import Link from "next/link";
import { BOOK_PATH, faqs } from "../lib/content";
import JsonLd from "../components/JsonLd";
import CtaBand from "../components/CtaBand";

export const metadata: Metadata = pageMeta("/how-it-works", "How It Works and FAQs", "How working with Mediawise runs: a 20 minute chat, a fixed price proposal, the build, then the results. Plus FAQs on pricing, tools and timing.");

const steps = [
  {
    title: "A 20 minute chat",
    body: "You tell me what's not working. I tell you straight whether I can help, and if I can't, who can. No slides and no hard sell.",
    detail: ["Online, or in person around Gladstone and Rockhampton"],
  },
  {
    title: "Your proposal",
    body: "If one of the automation builds fits, you get a fixed price proposal by email, and you accept it online. For anything bespoke, like a deeper look at where the business leaks or part time leadership, I quote it after the chat.",
    detail: ["Automation builds: fixed scope, fixed price", "Bespoke work: quoted upfront, after the chat"],
  },
  {
    title: "The build",
    body: "The deposit books your start date. We agree the build plan on the kickoff call, then I build and test it on your systems. Bespoke work runs as a project or as part time leadership, whichever suits.",
    detail: ["Most automation builds go live in 2 to 3 weeks"],
  },
  {
    title: "Check the numbers",
    body: "We record the number before a fix goes in and check it again afterwards, so you can see what changed.",
    detail: ["Automation builds include a 30 day results report"],
  },
];

export default function HowItWorks() {
  return (
    <>
      <section className="hero">
        <div className="container">
          <h1>Straight talk, then the work.</h1>
          <p className="lead">No strategy deck that sits in a drawer. Here&apos;s how a typical engagement runs.</p>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <ol className="journey">
            {steps.map((s) => (
              <li key={s.title}>
                <div>
                  <h2>{s.title}</h2>
                </div>
                <div>
                  <p className="lead">{s.body}</p>
                  <ul className="checks">
                    {s.detail.map((d) => <li key={d}>{d}</li>)}
                  </ul>
                </div>
              </li>
            ))}
          </ol>
          <div className="btn-row">
            <a className="btn btn-primary" href={BOOK_PATH}>Book the 20 minute chat</a>
            <Link className="btn btn-ghost" href="/pricing">See pricing</Link>
          </div>
        </div>
      </section>

      <section className="section white" id="faq">
        <div className="container intro-split top">
          <h2>Common questions</h2>
          <div className="faq">
            {faqs.map((f) => (
              <details key={f.q}>
                <summary>{f.q}</summary>
                <p>{f.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <JsonLd data={{
        "@context": "https://schema.org",
        "@type": "FAQPage",
        mainEntity: faqs.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })),
      }} />

      <CtaBand />
    </>
  );
}
