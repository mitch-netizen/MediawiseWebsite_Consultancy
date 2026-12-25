// Questions for the on-site enquiry form. Every question is required. Follow-ups only show (and only count) when
// their parent answer matches, so people see a short form that still diagnoses the right problem.

export type Q = {
  id: string;
  label: string;
  type: "text" | "email" | "tel" | "single" | "multi" | "yesno";
  options?: string[];
  // Show only when another answer matches. `includes` is for multi-select questions.
  showIf?: { id: string; equals?: string; includes?: string };
  autoComplete?: string;
};

const YN = ["Yes", "No"];

export const OFFERS = [
  "Never miss an enquiry",
  "Quotes out the same day",
  "Get paid faster",
  "Onboarding on autopilot",
  "Monday morning numbers",
  "Not sure yet",
];

export const ABOUT_YOU: Q[] = [
  { id: "name", label: "Your name", type: "text", autoComplete: "name" },
  { id: "email", label: "Email", type: "email", autoComplete: "email" },
  { id: "business", label: "Business name", type: "text", autoComplete: "organization" },
  { id: "mobile", label: "Mobile number", type: "tel", autoComplete: "tel" },
];

export const QUESTIONS: Q[] = [
  { id: "industry", label: "Industry", type: "single", options: ["Trades and construction", "Professional services", "Health and wellbeing", "Retail and hospitality", "Property", "Other"] },
  { id: "team", label: "Team size", type: "single", options: ["Just me", "2 to 5", "6 to 15", "16 or more"] },
  { id: "sources", label: "Where do your enquiries come from today?", type: "multi", options: ["Phone calls", "Website form", "Email", "Social media", "Referrals", "Other"] },
  { id: "calls_missed", label: "Roughly how many calls go unanswered in a week?", type: "single", options: ["None", "1 to 3", "4 to 10", "More than 10"], showIf: { id: "sources", includes: "Phone calls" } },
  { id: "reply_speed", label: "How quickly do you usually reply to a web or email enquiry?", type: "single", options: ["Within an hour", "Same day", "Next day or later"], showIf: { id: "sources", includes: "Website form" } },
  { id: "quote_time", label: "How long does it usually take to send a quote?", type: "single", options: ["Same day", "1 to 2 days", "3 to 7 days", "More than a week", "We do not send quotes"] },
  { id: "invoice_chasing", label: "How are invoices chased today?", type: "single", options: ["Automatically", "By hand when I remember", "A bookkeeper does it", "It is a problem"] },
  { id: "miss_enquiries", label: "Do you ever miss a call or take more than a few hours to reply to a new enquiry?", type: "yesno" },
  { id: "retype_details", label: "Do you type the same client details into more than one place?", type: "yesno" },
  { id: "onboarding_varies", label: "Is onboarding a new client different every time?", type: "yesno" },
  { id: "know_numbers", label: "Could you tell me last week's leads, quotes sent and cash in without digging for it?", type: "yesno" },
  { id: "accounting", label: "Do you already use accounting software such as Xero, MYOB or QuickBooks?", type: "yesno" },
  { id: "accounting_which", label: "Which one?", type: "single", options: ["Xero", "MYOB", "QuickBooks", "Other"], showIf: { id: "accounting", equals: "Yes" } },
  { id: "first_fix", label: "What would you most like fixed first?", type: "single", options: OFFERS },

  // Follow-ups for the chosen first fix
  { id: "f1_afterhours", label: "Does a missed call or after hours enquiry get an automatic reply today?", type: "yesno", showIf: { id: "first_fix", equals: "Never miss an enquiry" } },
  { id: "f1_logged", label: "Are new enquiries written down in one place (a CRM or spreadsheet)?", type: "yesno", showIf: { id: "first_fix", equals: "Never miss an enquiry" } },
  { id: "f2_template", label: "Do you build quotes from a template?", type: "yesno", showIf: { id: "first_fix", equals: "Quotes out the same day" } },
  { id: "f2_visit", label: "Do most quotes need a site visit or call first?", type: "yesno", showIf: { id: "first_fix", equals: "Quotes out the same day" } },
  { id: "f3_overdue", label: "Are any invoices sitting unpaid past 30 days right now?", type: "yesno", showIf: { id: "first_fix", equals: "Get paid faster" } },
  { id: "f3_reminders", label: "Do overdue invoices get a reminder without you having to remember?", type: "yesno", showIf: { id: "first_fix", equals: "Get paid faster" } },
  { id: "f4_email", label: "Do new starters fill in paper or emailed forms before their first shift?", type: "yesno", showIf: { id: "first_fix", equals: "Onboarding on autopilot" } },
  { id: "f4_agreement", label: "Do any of your staff hold tickets or licences you need to keep current, like a white card or RSA?", type: "yesno", showIf: { id: "first_fix", equals: "Onboarding on autopilot" } },
  { id: "f5_one_place", label: "Are your leads, quotes and payments tracked in one place?", type: "yesno", showIf: { id: "first_fix", equals: "Monday morning numbers" } },
  { id: "f5_others", label: "Does anyone besides you need those numbers each week?", type: "yesno", showIf: { id: "first_fix", equals: "Monday morning numbers" } },
  { id: "unsure_hurts", label: "Which one costs you the most?", type: "single", options: ["Lost enquiries", "Slow quotes", "Late payments", "Admin and onboarding", "Not tracking the numbers"], showIf: { id: "first_fix", equals: "Not sure yet" } },

  { id: "call_ok", label: "Would you be happy to take a 20 minute call this week to talk it through?", type: "yesno" },
];

export function visible(q: Q, answers: Record<string, string | string[]>): boolean {
  if (!q.showIf) return true;
  const a = answers[q.showIf.id];
  if (q.showIf.equals !== undefined) return a === q.showIf.equals;
  if (q.showIf.includes !== undefined) return Array.isArray(a) && a.includes(q.showIf.includes);
  return true;
}

export const YES_NO = YN;

// Australian mobile: 04xx xxx xxx, or +61 4xx xxx xxx.
export function cleanMobile(v: string): string | null {
  const d = v.replace(/[\s()-]/g, "");
  if (/^04\d{8}$/.test(d)) return d;
  if (/^\+?614\d{8}$/.test(d)) return "0" + d.replace(/^\+?61/, "");
  return null;
}
