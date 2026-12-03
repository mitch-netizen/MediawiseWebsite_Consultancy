// Client onboarding form (replaces the Jotform onboarding form). Option labels for systems must match
// between "systems you use" and "access you can give", because the flow compares them to list what is missing.
export const SYSTEMS = ["Microsoft 365", "Google Workspace", "Xero", "MYOB", "QuickBooks", "A job or CRM system", "Something else"];

export type OQ = {
  id: string;
  label: string;
  type: "text" | "email" | "tel" | "textarea" | "multi" | "select" | "datetime";
  options?: string[];
  optional?: boolean;
  hint?: string;
  autoComplete?: string;
};

export const ONBOARD_ABOUT: OQ[] = [
  { id: "business", label: "Business name", type: "text", autoComplete: "organization" },
  { id: "first", label: "Main contact first name", type: "text", autoComplete: "given-name" },
  { id: "last", label: "Main contact last name", type: "text", autoComplete: "family-name" },
  { id: "email", label: "Email", type: "email", autoComplete: "email" },
  { id: "mobile", label: "Mobile number", type: "tel", autoComplete: "tel" },
];

export const ONBOARD_QUESTIONS: OQ[] = [
  { id: "alerts", label: "Where should alerts and notifications go? (an email address or mobile)", type: "text" },
  { id: "used", label: "Which of these systems do you use today?", type: "multi", options: SYSTEMS },
  { id: "sysnames", label: "Name the systems and the plan or version if you know it", type: "text", hint: "For example Xero Standard, Microsoft 365 Business Premium." },
  { id: "access", label: "Which of those can you give me access to?", type: "multi", options: SYSTEMS, hint: "Pick the ones you can invite me to as a user." },
  { id: "noaccess", label: "Anything you can't or won't give access to, and why?", type: "textarea", optional: true },
  { id: "hours", label: "Business hours", type: "text", hint: "For example Mon to Fri 7 to 4." },
  { id: "reply", label: "How quickly do you want enquiries answered?", type: "select", options: ["Within 15 minutes", "Within an hour", "Same business day", "Next business day"] },
  { id: "nums", label: "Numbers you already know (enquiries a week, average job value, how long quotes take)", type: "textarea", optional: true },
  { id: "kickoff", label: "When would you like to kick off?", type: "datetime" },
  { id: "logo", label: "Link to your logo (or reply to my email with the file)", type: "text", optional: true },
];
