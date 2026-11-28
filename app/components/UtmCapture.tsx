"use client";
import { useEffect } from "react";
import { captureUtm } from "../lib/utm";

// Sits in the layout so campaign tags are saved whichever page an ad lands on.
export default function UtmCapture() {
  useEffect(() => {
    captureUtm();
  }, []);
  return null;
}
