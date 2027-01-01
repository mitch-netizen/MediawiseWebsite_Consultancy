// Questions for the on-site forms. Every shown question is required. Follow-ups only show (and only count) when
// their parent answer matches.
// QUESTIONS: the short enquiry form, whose job is to get the 20 minute chat booked.
// PREP_QUESTIONS: the questionnaire sent before the call (/prepare/), so the call time is well used.

export type Q = {
  id: string;
  label: string;
  type: "text" | "email" | "tel" | "single" | "multi" | "yesno";
  options?: string[];
  // Show only when another answer matches. `includes` is for multi-select questions.
  showIf?: { id: string; equals?: string; notEquals?: string; includes?: string };
  // Small heading shown above the first visible question of each section.
  section?: string;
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
  { id: "first_name", label: "First name", type: "text", autoComplete: "given-name" },
  { id: "last_name", label: "Last name", type: "text", autoComplete: "family-name" },
  { id: "email", label: "Email", type: "email", autoComplete: "email" },
  { id: "business", label: "Business name", type: "text", autoComplete: "organization" },
  { id: "mobile", label: "Mobile number", type: "tel", autoComplete: "tel" },
];

const NA = "Not applicable";
const YNA = ["Yes", "No", NA];

// Pre-call questionnaire, the same for everyone. Each section opens with a question that has a "Not applicable"
// answer; picking it skips the rest of that section, so a business only answers what fits it.
export const PREP_QUESTIONS: Q[] = [
  { id: "team", label: "Team size", type: "single", options: ["Just me", "2 to 5", "6 to 15", "16 or more"] },
  { id: "sources", label: "Where do your enquiries come from today?", type: "multi", options: ["Phone calls", "Website form", "Email", "Social media", "Referrals", "Other"] },
  { id: "calls_missed", label: "Roughly how many calls go unanswered in a week?", type: "single", options: ["None", "1 to 3", "4 to 10", "More than 10"], showIf: { id: "sources", includes: "Phone calls" } },
  { id: "reply_speed", label: "How quickly do you usually reply to a web or email enquiry?", type: "single", options: ["Within an hour", "Same day", "Next day or later"], showIf: { id: "sources", includes: "Website form" } },
  { id: "retype_details", label: "Do you type the same client details into more than one place?", type: "yesno" },
  { id: "accounting", label: "Do you already use accounting software such as Xero, MYOB or QuickBooks?", type: "yesno" },
  { id: "accounting_which", label: "Which one?", type: "single", options: ["Xero", "MYOB", "QuickBooks", "Other"], showIf: { id: "accounting", equals: "Yes" } },

  { id: "f1_afterhours", section: "Enquiries", label: "Does a missed call or after hours enquiry get an automatic reply today?", type: "single", options: YNA },
  { id: "f1_logged", section: "Enquiries", label: "Are new enquiries written down in one place (a CRM or spreadsheet)?", type: "yesno", showIf: { id: "f1_afterhours", notEquals: NA } },

  { id: "quote_time", section: "Quotes", label: "How long does it usually take to send a quote?", type: "single", options: ["Same day", "1 to 2 days", "3 to 7 days", "More than a week", NA] },
  { id: "f2_template", section: "Quotes", label: "Do you build quotes from a template?", type: "yesno", showIf: { id: "quote_time", notEquals: NA } },
  { id: "f2_visit", section: "Quotes", label: "Do most quotes need a site visit or call first?", type: "yesno", showIf: { id: "quote_time", notEquals: NA } },

  { id: "invoice_chasing", section: "Invoices", label: "How are overdue invoices chased today?", type: "single", options: ["Automatically", "By hand when I remember", "A bookkeeper does it", "It is a problem", NA] },
  { id: "f3_overdue", section: "Invoices", label: "Are any invoices sitting unpaid past 30 days right now?", type: "yesno", showIf: { id: "invoice_chasing", notEquals: NA } },

  { id: "f4_email", section: "New staff", label: "Do new starters fill in paper or emailed forms before their first shift?", type: "single", options: YNA },
  { id: "f4_agreement", section: "New staff", label: "Do any of your staff hold tickets or licences you need to keep current, like a white card or RSA?", type: "yesno", showIf: { id: "f4_email", notEquals: NA } },

  { id: "know_numbers", section: "Your numbers", label: "Could you tell me last week's leads, quotes sent and cash in without digging for it?", type: "single", options: YNA },
  { id: "f5_one_place", section: "Your numbers", label: "Are your leads, quotes and payments tracked in one place?", type: "yesno", showIf: { id: "know_numbers", notEquals: NA } },
  { id: "f5_others", section: "Your numbers", label: "Does anyone besides you need those numbers each week?", type: "yesno", showIf: { id: "know_numbers", notEquals: NA } },
];

// Short enquiry form for people not ready to book: contact details (ABOUT_YOU) plus these.
export const QUESTIONS: Q[] = [
  { id: "industry", label: "Industry", type: "single", options: ["Trades and construction", "Professional services", "Health and wellbeing", "Retail and hospitality", "Property", "Other"] },
  { id: "first_fix", label: "What would you most like fixed first?", type: "single", options: OFFERS },
  { id: "unsure_hurts", label: "Which one costs you the most?", type: "single", options: ["Lost enquiries", "Slow quotes", "Late payments", "Admin and onboarding", "Not tracking the numbers"], showIf: { id: "first_fix", equals: "Not sure yet" } },
];

export function visible(q: Q, answers: Record<string, string | string[]>): boolean {
  if (!q.showIf) return true;
  const a = answers[q.showIf.id];
  if (q.showIf.equals !== undefined) return a === q.showIf.equals;
  // notEquals waits for the opening answer, so a section stays short until it is answered.
  if (q.showIf.notEquals !== undefined) return a !== undefined && a !== "" && a !== q.showIf.notEquals;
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
