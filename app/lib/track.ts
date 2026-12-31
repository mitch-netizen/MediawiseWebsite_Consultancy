import { ADS_ID, ADS_LEAD_LABEL, GTM_ID } from "./content";
import { readUtm } from "./utm";

type Gtag = (...args: unknown[]) => void;
declare global {
  interface Window {
    gtag?: Gtag;
    fbq?: (...args: unknown[]) => void;
    dataLayer?: unknown[];
  }
}

export type MwEvent = "book_call_click" | "phone_click" | "email_click" | "pay_deposit_click" | "generate_lead" | "questionnaire_submit";

// Meta standard events that best match each action. Events left out here go to Tag Manager only.
const META: Partial<Record<MwEvent, string>> = {
  book_call_click: "Contact",
  phone_click: "Contact",
  email_click: "Contact",
  pay_deposit_click: "InitiateCheckout",
  generate_lead: "Lead",
};

// Sends one event to every tag that is switched on, with the campaign tags attached.
export function track(event: MwEvent, extra: Record<string, string> = {}) {
  if (typeof window === "undefined") return;
  const params = { ...readUtm(), page_path: window.location.pathname, ...extra };
  try {
    if (GTM_ID) {
      // Tag Manager listens for these as custom events (trigger on the event name, read the rest as variables).
      (window.dataLayer = window.dataLayer || []).push({ event, ...params });
    } else {
      window.gtag?.("event", event, params);
      if (event === "generate_lead" && ADS_ID && ADS_LEAD_LABEL) {
        window.gtag?.("event", "conversion", { send_to: `${ADS_ID}/${ADS_LEAD_LABEL}` });
      }
    }
    // The Meta pixel is loaded by the site, not GTM, so it always gets the event here.
    const metaEvent = META[event];
    if (metaEvent) window.fbq?.("track", metaEvent);
  } catch {
    /* never let tracking break the page */
  }
}
