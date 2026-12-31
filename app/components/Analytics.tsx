"use client";
import Script from "next/script";
import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";
import { GTM_ID, GA_MEASUREMENT_ID, ADS_ID, META_PIXEL_ID, BOOKING_URL } from "../lib/content";
import { track, type MwEvent } from "../lib/track";
import { readUtm } from "../lib/utm";

// Which link counts as which event. Booking and payment links leave the site, so the click is the signal.
function classify(href: string): MwEvent | null {
  if (href.startsWith("tel:")) return "phone_click";
  if (href.startsWith("mailto:")) return "email_click";
  if (href.startsWith(BOOKING_URL.split("?")[0])) return "book_call_click";
  if (/^https:\/\/(book|buy)\.stripe\.com\//.test(href)) return "pay_deposit_click";
  return null;
}

function MetaPixel() {
  if (!META_PIXEL_ID) return null;
  return (
    <Script id="meta-pixel" strategy="afterInteractive">{`
!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');
fbq('init','${META_PIXEL_ID}');fbq('track','PageView');`}</Script>
  );
}

export default function Analytics() {
  const pathname = usePathname();
  const first = useRef(true);
  // The pixel snippet sends PageView for the first load; later route changes need it sent by hand.
  useEffect(() => {
    if (first.current) { first.current = false; return; }
    if (GTM_ID) (window.dataLayer = window.dataLayer || []).push({ event: "route_change", page_path: pathname });
    window.fbq?.("track", "PageView");
  }, [pathname]);

  useEffect(() => {
    readUtm(); // keep campaign tags from whichever page the visitor lands on
    const onClick = (e: MouseEvent) => {
      const a = (e.target as Element | null)?.closest?.("a[href]");
      if (!a) return;
      const event = classify(a.getAttribute("href") || "");
      if (event) track(event);
    };
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);

  if (GTM_ID) {
    return (
      <>
        <Script id="gtm-init" strategy="afterInteractive">{`
window.dataLayer=window.dataLayer||[];window.dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});
var f=document.getElementsByTagName('script')[0],j=document.createElement('script');j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id=${GTM_ID}';f.parentNode.insertBefore(j,f);`}</Script>
        <noscript><iframe src={`https://www.googletagmanager.com/ns.html?id=${GTM_ID}`} height="0" width="0" style={{ display: "none", visibility: "hidden" }} title="Google Tag Manager" /></noscript>
        <MetaPixel />
      </>
    );
  }

  const gtagId = GA_MEASUREMENT_ID || ADS_ID;
  return (
    <>
      {gtagId && (
        <>
          <Script src={`https://www.googletagmanager.com/gtag/js?id=${gtagId}`} strategy="afterInteractive" />
          <Script id="gtag-init" strategy="afterInteractive">{`
window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}window.gtag=gtag;
gtag('js',new Date());
${GA_MEASUREMENT_ID ? `gtag('config','${GA_MEASUREMENT_ID}');` : ""}
${ADS_ID ? `gtag('config','${ADS_ID}');` : ""}`}</Script>
        </>
      )}
      <MetaPixel />
    </>
  );
}
