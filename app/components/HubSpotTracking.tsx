"use client";
import Script from "next/script";
import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";

// HubSpot tracking code (account 444059314, Asia Pacific data centre). Records page views and form
// activity against HubSpot contacts. Public identifier, not a secret. Set to "" to switch it off.
const HUBSPOT_PORTAL_ID = "444059314";

declare global {
  interface Window {
    _hsq?: unknown[][];
  }
}

export default function HubSpotTracking() {
  const pathname = usePathname();
  const first = useRef(true);

  // HubSpot records the first page view itself. Pages reached through next/link don't reload the
  // script, so tell HubSpot about each later page by hand (its single page app instructions).
  useEffect(() => {
    if (!HUBSPOT_PORTAL_ID) return;
    if (first.current) { first.current = false; return; }
    const _hsq = (window._hsq = window._hsq || []);
    _hsq.push(["setPath", pathname + window.location.search]);
    _hsq.push(["trackPageView"]);
  }, [pathname]);

  if (!HUBSPOT_PORTAL_ID) return null;
  return (
    <Script
      id="hs-script-loader"
      src={`https://js-ap1.hs-scripts.com/${HUBSPOT_PORTAL_ID}.js`}
      strategy="afterInteractive"
    />
  );
}
