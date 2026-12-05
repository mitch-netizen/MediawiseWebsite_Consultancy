import type { Metadata } from "next";
import { pageMeta } from "../lib/seo";
import AgreementClient from "../components/AgreementClient";

// Private proposal and acceptance page, opened from a personal link. Kept out of search results.
export const metadata: Metadata = {
  ...pageMeta("/agreement", "Your proposal", "Your Mediawise Solutions proposal."),
  robots: { index: false, follow: false },
};

export default function Agreement() {
  return (
    <>
      <section className="hero" style={{ paddingBottom: 32 }}>
        <div className="container">
          <span className="eyebrow">Your proposal</span>
          <h1>Review and accept.</h1>
          <p className="lead">This page is private to you. We text a code to your mobile so only you can open and accept it.</p>
        </div>
      </section>
      <section className="section">
        <div className="container">
          <AgreementClient />
        </div>
      </section>
    </>
  );
}
