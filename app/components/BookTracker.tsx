"use client";
import { useEffect } from "react";
import { track } from "../lib/track";

// Buttons on the site that lead here are counted as book_call_click when they are clicked.
// Someone who lands straight on /book (an email, an ad, a typed address) has not clicked one, so count that visit.
export default function BookTracker() {
  useEffect(() => {
    try {
      const nav = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming | undefined;
      if (nav && new URL(nav.name).pathname.replace(/\/$/, "") === "/book") track("book_call_click", { source: "book_page_landing" });
    } catch {
      /* ignore */
    }
  }, []);
  return null;
}
