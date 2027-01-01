export const LINKEDIN_URL = "https://www.linkedin.com/company/mediawise-solutions/";
export const GOOGLE_PROFILE_URL = "https://maps.app.goo.gl/Hyzm9KtwaJgj87Lw8";
export const SITE_URL = "https://mediawisesolutions.au";
// 31 Dec: HubSpot meetings ("20 Min Discovery") in place of Microsoft Bookings. Its form asks the pre-call questions,
// and F27 picks the booking up from HubSpot.
export const BOOKING_URL = "https://meetings-ap1.hubspot.com/mws/20-min-discovery";
// Every "Book a call" button goes here: the contact page opens on the calendar, and its form asks the discovery questions.
export const BOOK_PATH = "/contact/#book";
export const EMAIL = "mitch@mediawisesolutions.au";
export const PHONE = "0409 265 711";
export const PHONE_HREF = "tel:+61409265711";
export const ABN = "27 565 980 600";

// Tracking IDs. Leave blank to switch a tag off. They can also be set at build time in Cloudflare Pages
// (NEXT_PUBLIC_GA_ID, NEXT_PUBLIC_ADS_ID, NEXT_PUBLIC_ADS_LEAD_LABEL, NEXT_PUBLIC_META_PIXEL_ID).
// These are public identifiers, not secrets.
// Google Tag Manager container. When set, GTM owns GA4 and Google Ads (configure them inside GTM) and the GA and Ads
// IDs below are ignored. The Meta pixel is loaded by the site itself either way, so don't add it in GTM too.
export const GTM_ID = process.env.NEXT_PUBLIC_GTM_ID ?? "GTM-WRRHTZBX";
export const GA_MEASUREMENT_ID = process.env.NEXT_PUBLIC_GA_ID ?? ""; // GA4, looks like G-XXXXXXXXXX
export const ADS_ID = process.env.NEXT_PUBLIC_ADS_ID ?? ""; // Google Ads, looks like AW-1234567890
export const ADS_LEAD_LABEL = process.env.NEXT_PUBLIC_ADS_LEAD_LABEL ?? ""; // conversion label for a submitted enquiry
export const META_PIXEL_ID = process.env.NEXT_PUBLIC_META_PIXEL_ID ?? "2242248069626740"; // Mediawise Solutions pixel

// Campaign landing pages get a stripped back header and footer (no menu to wander off through).
export const LANDING_PATHS = ["/get-paid-faster-chat"];

export type Offer = {
  slug: string;
  number: string;
  name: string;
  headline: string;
  problem: string;
  fixes: string;
  included: string[];
  excluded: string[];
  measure: string;
  price: number;
  carePlan: number;
  weeks: number;
  goLiveDay: number;
};

export const offers: Offer[] = [
  {
    slug: "never-miss-an-enquiry",
    number: "01",
    name: "Never miss an enquiry",
    headline: "Every missed call is a job for someone else.",
    problem:
      "You're on the tools, on the floor or with a customer, and the phone goes to voicemail. Web enquiries sit there overnight. By the time you call back, they've booked someone who answered.",
    fixes:
      "Every enquiry gets an instant reply, lands in one list, and can book straight into your calendar.",
    included: [
      "Missed call text back from your business number, with a booking or callback link",
      "Website and Facebook enquiry forms routed into one lead list",
      "An instant reply to every web enquiry, plus an alert to you or your team",
      "Online booking linked to your calendar",
      "A weekly summary of enquiries received, answered and booked",
    ],
    excluded: [
      "Voice AI receptionists (quoted separately)",
      "New websites, call centres or answering services",
      "More than 2 lead sources ($250 each after that)",
    ],
    measure: "Enquiries captured each week, and how fast you reply",
    price: 1950,
    carePlan: 195,
    weeks: 2,
    goLiveDay: 10,
  },
  {
    slug: "quotes-out-the-same-day",
    number: "02",
    name: "Quotes out the same day",
    headline: "Quotes out the same day. Chased for you.",
    problem:
      "Quotes get built by hand at 9pm, and the ones that go quiet never get followed up. That's work you've already earned walking out the door.",
    fixes:
      "Job details are captured once, the quote builds from a template, and follow ups go out on their own.",
    included: [
      "One job intake form, on the web or a tablet",
      "Up to 3 branded quote templates in your quoting or job system (or Word if you have none)",
      "Quotes generated automatically from the intake form",
      "Follow ups at day 2 and day 5 by email and SMS, stopping when the quote is accepted",
      "A quote register showing sent, won and lost, with your weekly win rate",
    ],
    excluded: [
      "Pricing strategy or rate card changes",
      "More than 3 templates ($350 each after that)",
      "Moving old quotes across",
    ],
    measure: "Time from enquiry to quote sent, and your quote win rate",
    price: 2950,
    carePlan: 195,
    weeks: 3,
    goLiveDay: 15,
  },
  {
    slug: "get-paid-faster",
    number: "03",
    name: "Get paid faster",
    headline: "Stop chasing invoices. Get paid faster.",
    problem:
      "Chasing money is awkward, so it doesn't happen until cash gets tight. Meanwhile invoices drift past 30, 60, 90 days.",
    fixes:
      "Your accounting system does the follow ups, politely and on time, and every invoice carries a pay now link.",
    included: [
      "Staged reminders in Xero or MYOB: before due, on the day, and 7 and 14 days overdue",
      "Reminder wording rewritten to sound like you",
      "A pay now link on every invoice",
      "A weekly list of who owes you what",
      "An alert for anything more than 30 days overdue",
    ],
    excluded: [
      "Debt collection or legal recovery",
      "Bookkeeping or reconciling past accounts",
      "Changes to your credit terms",
    ],
    measure: "Average days to get paid, and dollars more than 30 days overdue",
    price: 1450,
    carePlan: 145,
    weeks: 2,
    goLiveDay: 10,
  },
  {
    slug: "onboarding-on-autopilot",
    number: "04",
    name: "Onboarding on autopilot",
    headline: "New starters. No paper. No chasing.",
    problem:
      "Contracts printed and lost, tax and super forms half filled in, and nobody knows whose white card or RSA runs out next month.",
    fixes:
      "One digital pack gets a new starter ready before their first shift, and you're warned before any licence expires.",
    included: [
      "A digital onboarding pack: contract, TFN declaration, super choice, bank details and emergency contact",
      "E-signature on the employment contract",
      "An induction checklist with sign off, stored against each staff member",
      "A licence and ticket register (RSA, white card, first aid) with alerts 30 days before expiry",
      "New starter details passed to your payroll or rostering system, where it connects",
    ],
    excluded: [
      "Writing employment contracts or policies",
      "Award interpretation or HR advice",
      "Payroll setup, or more than 2 role types ($300 each after that)",
    ],
    measure: "Hours from offer accepted to ready to work, and expired or missing tickets",
    price: 2950,
    carePlan: 195,
    weeks: 3,
    goLiveDay: 15,
  },
  {
    slug: "monday-morning-numbers",
    number: "05",
    name: "Monday morning numbers",
    headline: "Your whole business on one page. Every Monday.",
    problem:
      "Your numbers live in five different systems, so you only find out how last month went when the accountant tells you.",
    fixes:
      "One page lands in your inbox every Monday with the numbers that matter, pulled from the systems you already use.",
    included: [
      "A one page dashboard with up to 8 measures, such as revenue, wages percentage, cash, debtors and pipeline",
      "Connections to up to 3 data sources: accounting, POS or job system, rostering",
      "Automatic refresh and a Monday morning email",
      "One round of changes to the layout and measures",
    ],
    excluded: [
      "Cleaning or rebuilding old data",
      "More than 3 data sources ($400 each after that)",
      "Custom forecasting models",
    ],
    measure: "Hours a week you spend pulling numbers together",
    price: 2450,
    carePlan: 295,
    weeks: 3,
    goLiveDay: 15,
  },
];

// Payment schedule text for a bundle deposit percentage.
export function paymentSchedule(depositPercent: number) {
  return depositPercent >= 50 ? "50% deposit, 50% on go live" : `${depositPercent}% deposit, 30% at build complete, 30% on go live`;
}

export const bundles = [
  { name: "Starter", includes: "01 and 03", price: 2950, carePlan: 295, saving: 450, deposit: 1475, depositPercent: 50, payUrl: "https://book.stripe.com/4gMdRbeHl9Wu1CPccZf7i07" },
  { name: "Growth", includes: "01, 02 and 03", price: 5450, carePlan: 445, saving: 900, deposit: 2180, depositPercent: 40, payUrl: "https://book.stripe.com/4gM5kFar5c4C1CPfpbf7i08" },
  { name: "Full system", includes: "All five", price: 9750, carePlan: 695, saving: 2000, deposit: 3900, depositPercent: 40, payUrl: "https://book.stripe.com/bJe3cx42Hb0y81d3Gtf7i09" },
];

// Stripe payment links for the booking deposit on each fixed price build (GST added at checkout).
export const offerPayments: Record<string, { deposit: number; url: string }> = {
  "never-miss-an-enquiry": { deposit: 975, url: "https://book.stripe.com/aFa28teHl5GegxJ5OBf7i02" },
  "quotes-out-the-same-day": { deposit: 1475, url: "https://book.stripe.com/dRm5kFgPt4Ca6X91ylf7i03" },
  "get-paid-faster": { deposit: 725, url: "https://book.stripe.com/5kQaEZ0QvfgOa9lfpbf7i04" },
  "onboarding-on-autopilot": { deposit: 1475, url: "https://book.stripe.com/cNifZj1Uz5Gecht4Kxf7i05" },
  "monday-morning-numbers": { deposit: 1225, url: "https://book.stripe.com/aFa5kF8iX0lU95h4Kxf7i06" },
};

// Stripe payment links for monthly care plans (GST added at checkout, 3 month minimum).
// Not shown on the public site: send the link at go live, because it charges straight away.
export const carePlanLinks: Record<string, { monthly: number; url: string }> = {
  "never-miss-an-enquiry": { monthly: 195, url: "https://buy.stripe.com/00waEZ2YDgkSbdp0uhf7i0a" },
  "quotes-out-the-same-day": { monthly: 195, url: "https://buy.stripe.com/00wbJ342H0lUftF1ylf7i0b" },
  "get-paid-faster": { monthly: 145, url: "https://buy.stripe.com/3cIeVf2YDfgOgxJ7WJf7i0c" },
  "onboarding-on-autopilot": { monthly: 195, url: "https://buy.stripe.com/14AeVf0Qv5GeepBdh3f7i0d" },
  "monday-morning-numbers": { monthly: 295, url: "https://buy.stripe.com/14A28tar59Wua9lccZf7i0e" },
  starter: { monthly: 295, url: "https://buy.stripe.com/7sYeVffLp2u26X990Nf7i0f" },
  growth: { monthly: 445, url: "https://buy.stripe.com/cNifZjfLpecKbdp4Kxf7i0g" },
  full: { monthly: 695, url: "https://buy.stripe.com/9B614p7eT7Om5T5dh3f7i0h" },
};

export type Area = {
  slug: string;
  name: string;
  seoTitle: string;
  seoDescription: string;
  stages: string;
  tone: "gold" | "teal" | "blue";
  headline: string;
  intro: string;
  leaks: string[];
  work: { title: string; body: string }[];
  formats: string[];
};

export const areas: Area[] = [
  {
    slug: "marketing",
    name: "Marketing",
    seoTitle: "Marketing Consultant, Central Queensland",
    seoDescription: "Marketing strategy, campaigns and part time marketing leadership for regional businesses, with every dollar tied to enquiries and revenue.",
    stages: "Get found",
    tone: "gold",
    headline: "Marketing that's judged on the work it brings in.",
    intro:
      "Most businesses your size spend real money on marketing every month and can't say what comes back. I set the strategy, run the campaigns or lead your team, and tie every dollar to enquiries and revenue.",
    leaks: [
      "Ad spend nobody can tie back to a sale",
      "An agency report full of reach and impressions, and no mention of jobs",
      "Campaigns that start strong and stop when things get busy",
      "Enquiries arriving from five places with no one tracking where they came from",
    ],
    work: [
      { title: "Marketing strategy", body: "A plan built backwards from your revenue target: who you're chasing, what you say to them, where, and what it should cost per enquiry." },
      { title: "Campaigns", body: "Google, Meta and local media campaigns, planned and run properly, with the tracking set up before a dollar is spent." },
      { title: "Reporting", body: "One page you can read in five minutes: spend, enquiries, cost per enquiry and the work it turned into." },
      { title: "Fractional marketing leadership", body: "A part time head of marketing who sits in your leadership meetings, manages suppliers and keeps the plan moving." },
    ],
    formats: ["Strategy projects", "Monthly campaign management", "Part time marketing lead"],
  },
  {
    slug: "revenue-and-sales",
    name: "Revenue and sales",
    seoTitle: "Sales and Revenue Consultant, Regional QLD",
    seoDescription: "Revenue diagnostics, sales process and team coaching for regional businesses, from a leader who has carried a target and led a team of 12.",
    stages: "Win the work",
    tone: "teal",
    headline: "Win more of the work you're already paying to attract.",
    intro:
      "Once the enquiries are coming in, the money is won or lost in the follow up. I spent a decade running regional sales teams. I find where work slips through and build a sales rhythm your team will actually follow.",
    leaks: [
      "Quotes that go quiet and never get chased",
      "A pipeline that lives in heads, inboxes and the back of a diary",
      "Pricing that hasn't been looked at in years",
      "Good salespeople with no process, and no way to tell who's doing well",
    ],
    work: [
      { title: "Revenue diagnostics", body: "A clear look at where revenue comes from, where it leaks and what the fixes are worth, in order of payback." },
      { title: "Sales process and pipeline", body: "Stages, follow up rules and a CRM set up so every opportunity has an owner and a next step." },
      { title: "Sales team coaching", body: "Coaching and training for your team from someone who has carried a target and led a team of 12." },
      { title: "Pricing and quoting reviews", body: "How you price, how you quote and how fast it goes out, compared with what wins." },
    ],
    formats: ["Revenue diagnostics", "Sales process builds", "Ongoing coaching", "Part time revenue lead"],
  },
  {
    slug: "systems-and-automation",
    name: "Systems and automation",
    seoTitle: "Power Automate Consultant, Queensland",
    seoDescription: "Fixed price Power Automate builds and custom workflows that take the copy and paste out of your week. Live in 2 to 3 weeks.",
    stages: "Deliver it and get paid",
    tone: "blue",
    headline: "Deliver and bill without the double handling.",
    intro:
      "The handoffs between enquiry, job, invoice and payment are where hours quietly disappear. I build them in Power Automate on Microsoft 365 and connect the tools you already pay for, so the work moves on its own.",
    leaks: [
      "The same job keyed into three different systems",
      "Invoices sitting at 45 days because nobody had time to chase",
      "New starters onboarded from a folder of old PDFs",
      "Finding out how last month went when the accountant tells you",
    ],
    work: [
      { title: "Fixed price builds", body: "Five common fixes with a set scope and price, live in 2 to 3 weeks. Enquiries, quotes, invoices, onboarding and weekly numbers." },
      { title: "Custom workflows", body: "Approvals, job handoffs, reporting and anything else that runs on copy and paste, built across your systems." },
      { title: "Systems review", body: "A map of the tools you pay for, what each one should be doing, and where they should talk to each other." },
      { title: "Care plans", body: "Monitoring, fixes when a connected app changes, and small improvements each month." },
    ],
    formats: ["Five fixed price builds", "Custom projects", "Monthly care plans"],
  },
];

export const aud = (n: number) => `$${n.toLocaleString("en-AU")}`;

export const faqs = [
  {
    q: "Who does Mediawise Solutions work with?",
    a: "Established regional Australian businesses, usually turning over between $1M and $20M, with a team, a stack of software and growth that is costing more effort than it should.",
  },
  {
    q: "Where is Mediawise Solutions based?",
    a: "Central Queensland. Mitch Harris works in person around Gladstone and Rockhampton, and online with businesses right across Australia.",
  },
  {
    q: "What does Mediawise Solutions help with?",
    a: "Three areas that make up the chain from first enquiry to cash in the bank: marketing (getting found), revenue and sales (winning the work), and systems and automation (delivering the work and getting paid).",
  },
  {
    q: "How much does it cost?",
    a: "The five automation builds have a fixed scope and a fixed price, from $1,450 to $2,950 plus GST (bundles up to $9,750), with optional monthly care plans. All other work, including marketing, sales, diagnostics and part time leadership, is bespoke and quoted to suit the business.",
  },
  {
    q: "How long does an automation build take?",
    a: "Each of the five fixed price automation builds goes live in 2 to 3 weeks from kickoff, with 14 days of support after go live and a results report 30 days later.",
  },
  {
    q: "What software do you use for automation?",
    a: "Microsoft Power Automate on Microsoft 365, connected to the tools the business already pays for, such as Xero or MYOB. Mitch Harris holds certifications in Power Automate, Smartsheet and advanced Salesforce CRM reporting.",
  },
  {
    q: "Who owns the software and automations?",
    a: "The business does. Software subscriptions are set up in the client's name and paid by the client.",
  },
  {
    q: "What is Mitch Harris's background?",
    a: "A decade in commercial leadership. As General Sales Manager at Southern Cross Austereo he led a team of 12 and a portfolio of around $7M across Rockhampton, Gladstone and Emerald, and took the region to the number one national regional revenue ranking. He has also worked at Coca-Cola Amatil and in hospitality management. He founded Mediawise Solutions in 2023.",
  },
  {
    q: "How do I get started?",
    a: "Book a 20 minute chat at mediawisesolutions.au. You explain what is not working, and Mitch tells you straight whether he can help.",
  },
];
