import type { Metadata } from "next";
import { pageMeta } from "../lib/seo";
import { ABN, EMAIL } from "../lib/content";

export const metadata: Metadata = pageMeta("/privacy", "Privacy Policy", "How Mediawise Solutions collects, uses and protects personal information from enquiries, bookings and clients.");

export default function Privacy() {
  return (
    <section className="section">
      <div className="container legal">
        <span className="eyebrow">Legal</span>
        <h1>Privacy policy</h1>
        <p className="muted">Last updated 2 January 2027.</p>
        <p>
          Mediawise Solutions (ABN {ABN}) is run by Mitch Harris, a sole trader based in Central Queensland. This page explains what personal information I collect, why, and what you can do about it. I handle personal information in line with the Australian Privacy Principles.
        </p>

        <h2>What I collect</h2>
        <ul>
          <li><strong>Enquiries.</strong> When you use the enquiry form: your name, business name, email, mobile, industry, what is costing you the most time, and which offer you are interested in.</li>
          <li><strong>Bookings.</strong> When you book a 20 minute chat: your name, email, mobile, business name and your answers to the booking questions, held in HubSpot and my calendar.</li>
          <li><strong>Accepting a proposal.</strong> When you accept a proposal online, I text a security code to your mobile and record the time, the name you type, the last digits of the mobile you verified, your IP address and your device and browser type, as proof of the acceptance.</li>
          <li><strong>Clients.</strong> Onboarding answers, agreements, invoices and payment records, and the access I need to the business systems I build in.</li>
          <li><strong>Website chat.</strong> When you use the chat on this site: what you type, and the name, email, mobile and business details you give it to book a chat or pass a message to me. The chat is an AI assistant; it sends your messages to an AI model to write its replies.</li>
          <li><strong>Website use.</strong> Pages visited, device and browser type, and how you reached the site, including campaign tags in the link you clicked (for example, which ad). This uses cookies and similar technology from analytics, advertising and customer record providers such as Google, Meta and HubSpot, where those are switched on.</li>
        </ul>

        <h2>Why I collect it</h2>
        <ul>
          <li>To reply to you, book and prepare for a chat, and quote for work.</li>
          <li>To deliver, invoice and support the work.</li>
          <li>To follow up on an enquiry you made, and to tell past clients about relevant services. Every marketing email has an unsubscribe option, and you can also just ask me to stop.</li>
          <li>To understand which pages and ads bring in genuine enquiries, so I can spend less on the ones that do not.</li>
          <li>To meet legal, tax and record keeping duties.</li>
        </ul>

        <h2>Who sees it</h2>
        <p>I do not sell personal information. It is held and processed by the service providers I use to run the business, who may store it outside Australia, including in the United States:</p>
        <ul>
          <li>Microsoft 365 (email, calendar, Teams, OneDrive and SharePoint lists)</li>
          <li>Microsoft Azure (runs the Claude AI model from Anthropic that answers the website chat; chats may be processed outside Australia)</li>
          <li>Stripe (deposit and care plan payments; I never see your card number)</li>
          <li>Xero (invoicing and accounts)</li>
          <li>Mobile Message (sending text messages, including security codes)</li>
          <li>Anthropic (the Claude AI assistant, which helps me prepare drafts)</li>
          <li>Cloudflare (website hosting, website forms, spam checks and security)</li>
          <li>Google and Meta (website analytics and advertising measurement, where used)</li>
          <li>HubSpot (customer records, booking a chat, and website analytics that link visits to enquiries)</li>
        </ul>
        <p>I may also disclose information where the law requires it, or with your consent.</p>

        <h2>How I use AI</h2>
        <p>
          I use an AI assistant, Claude by Anthropic, to read enquiry and client details and prepare draft emails, texts and proposals. I check and approve those drafts before they are sent to you.
        </p>
        <p>
          The chat on this website is also an AI assistant (Claude, run in Microsoft Azure). It answers from the information on this site, and it only books a chat or passes a message to me after you confirm the details. This website doesn't store your chat; anything you ask it to pass on goes into my customer records in HubSpot.
        </p>

        <h2>Cookies and ad measurement</h2>
        <p>
          The site may use cookies from Google, Meta and HubSpot to measure visits and the results of advertising. You can block or clear cookies in your browser settings, or opt out of Google and Meta ad personalisation in your account settings with those providers. The site still works without them.
        </p>

        <h2>Keeping it safe, and how long</h2>
        <p>
          Information is held in password protected accounts with the providers above. I keep it for as long as I need it to run the business and meet legal duties, including the five years tax law requires for financial records. Enquiries that go nowhere are cleared out periodically.
        </p>

        <h2>Your rights</h2>
        <p>
          You can ask to see the personal information I hold about you, ask me to correct it, or ask me to delete it where I am able to. Email <a href={`mailto:${EMAIL}`}>{EMAIL}</a> and I will respond within 30 days. If you are not happy with my response, you can complain to the Office of the Australian Information Commissioner at oaic.gov.au.
        </p>

        <h2>Changes</h2>
        <p>If this policy changes, the new version goes on this page with a new date.</p>
      </div>
    </section>
  );
}
