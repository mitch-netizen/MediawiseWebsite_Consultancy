import type { Metadata } from "next";
import { pageMeta } from "../lib/seo";
import OnboardingForm from "../components/OnboardingForm";

// Client onboarding: sent to clients after they say yes. Kept out of search results.
export const metadata: Metadata = {
  ...pageMeta("/onboarding", "Client onboarding", "Onboarding details for Mediawise Solutions clients."),
  robots: { index: false, follow: false },
};

export default function Onboarding() {
  return (
    <>
      <section className="hero" style={{ paddingBottom: 48 }}>
        <div className="container">
          <span className="eyebrow">Onboarding</span>
          <h1>Let&apos;s get you set up.</h1>
          <p className="lead">About 5 minutes. This tells me what I need to build your automation and who to get access from.</p>
        </div>
      </section>
      <section className="section">
        <div className="container split">
          <div>
            <OnboardingForm />
          </div>
        </div>
      </section>
    </>
  );
}
