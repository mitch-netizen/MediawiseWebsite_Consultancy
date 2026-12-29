import Script from "next/script";

// HubSpot tracking code (account 444059314, Asia Pacific data centre). Records page views and form
// activity against HubSpot contacts. Public identifier, not a secret. Set to "" to switch it off.
const HUBSPOT_PORTAL_ID = "444059314";

export default function HubSpotTracking() {
  if (!HUBSPOT_PORTAL_ID) return null;
  return (
    <Script
      id="hs-script-loader"
      src={`https://js-ap1.hs-scripts.com/${HUBSPOT_PORTAL_ID}.js`}
      strategy="afterInteractive"
    />
  );
}
