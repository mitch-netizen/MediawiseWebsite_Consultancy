"use client";
import { useSyncExternalStore } from "react";
import { ENQUIRY_FORM_URL } from "../lib/content";
import { readUtm } from "../lib/utm";

// Maps campaign tags in the page address to the hidden Jotform fields (source, campaign, ad).
const FIELDS: Record<string, string> = {
  utm_source: "q9_textbox7",
  utm_campaign: "q10_textbox8",
  utm_content: "q11_textbox9",
};

function formSrc() {
  const tags = readUtm() as Record<string, string | undefined>;
  const q = Object.entries(FIELDS)
    .filter(([k]) => tags[k])
    .map(([k, field]) => `${field}=${encodeURIComponent(tags[k]!)}`)
    .join("&");
  return q ? `${ENQUIRY_FORM_URL}?${q}` : ENQUIRY_FORM_URL;
}

const subscribe = () => () => {};

export default function EnquiryForm({ title = "Mediawise Solutions enquiry form" }: { title?: string }) {
  // Server and first paint use the plain form address; the browser then swaps in the one carrying the tags.
  const src = useSyncExternalStore(subscribe, formSrc, () => ENQUIRY_FORM_URL);
  return <iframe className="form-embed" src={src} title={title} loading="lazy" />;
}
