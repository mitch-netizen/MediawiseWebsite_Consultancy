import type { Metadata } from "next";
import { Suspense } from "react";
import { pageMeta } from "../lib/seo";
import EnquiryForm from "../components/EnquiryForm";

// Pre-call questionnaire. The link (/prepare/?id=<pipeline id>&e=<email>) goes out in the "Before our chat" email
// once someone books the 20 minute chat. Kept out of search results.
export const metadata: Metadata = {
  ...pageMeta("/prepare", "Before our chat", "A few quick questions before your 20 minute chat with Mediawise Solutions."),
  robots: { index: false, follow: false },
};

export default function Prepare() {
  return (
    <>
      <section className="hero" style={{ paddingBottom: 48 }}>
        <div className="container">
          <span className="eyebrow">Before our chat</span>
          <h1>A few quick questions.</h1>
          <p className="lead">About 3 minutes. If a section doesn&apos;t fit your business, pick Not applicable and it skips ahead.</p>
        </div>
      </section>
      <section className="section">
        <div className="container split">
          <div>
            <Suspense>
              <EnquiryForm variant="prepare" />
            </Suspense>
          </div>
        </div>
      </section>
    </>
  );
}
