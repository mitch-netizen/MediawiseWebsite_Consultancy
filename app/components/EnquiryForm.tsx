"use client";
import { useEffect, useState } from "react";
import { ENQUIRY_FORM_URL } from "../lib/content";
import { captureUtm, UTM_FIELDS } from "../lib/utm";

export default function EnquiryForm({ title = "Mediawise Solutions enquiry form" }: { title?: string }) {
  const [src, setSrc] = useState(ENQUIRY_FORM_URL);

  useEffect(() => {
    const tags = captureUtm();
    const q = Object.entries(UTM_FIELDS)
      .filter(([k]) => tags[k])
      .map(([k, field]) => `${field}=${encodeURIComponent(tags[k])}`)
      .join("&");
    if (q) setSrc(`${ENQUIRY_FORM_URL}?${q}`);
  }, []);

  return <iframe className="form-embed" src={src} title={title} loading="lazy" />;
}
