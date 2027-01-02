"use client";
import { useEffect } from "react";

// Website chat: the "Mediawise Solutions Assistant" customer conversation agent in Copilot Studio
// (Microsoft Omnichannel live chat widget). It answers questions about all Mediawise services, books
// the 20 minute chat (Power Automate F29, F30) and passes questions and change requests to Mitch (F31).
// These ids are the widget's public embed values from Copilot Studio > Deploy > Web chat, not secrets.
// Set CHAT_ENABLED to false to switch the chat off.
const CHAT_ENABLED = true;
const SCRIPT_ID = "Microsoft_Omnichannel_LCWidget";
const ATTRS: Record<string, string> = {
  "data-app-id": "96d085df-531c-41d8-8bd5-5e4b71c588db",
  "data-lcw-version": "prod",
  "data-org-id": "591e5912-70ef-f111-84dd-002248942ac4",
  "data-org-url": "https://m-591e5912-70ef-f111-84dd-002248942ac4.au.omnichannelengagementhub.com",
  "data-widget-ui-version": "modern",
};
const PRIMARY_SRC = "https://oc-cdn-public-oce.azureedge.net/livechatwidget/scripts/LiveChatBootstrapper.js";
const FALLBACK_SRC = "https://ocprodpublicocegs.blob.core.windows.net/livechatwidget/scripts/LiveChatBootstrapper.js";

function addScript(src: string, onError?: () => void) {
  const s = document.createElement("script");
  s.id = SCRIPT_ID;
  s.src = src;
  s.async = true;
  for (const [k, v] of Object.entries(ATTRS)) s.setAttribute(k, v);
  if (onError) s.onerror = onError;
  document.body.appendChild(s);
  return s;
}

export default function ChatWidget() {
  useEffect(() => {
    if (!CHAT_ENABLED || document.getElementById(SCRIPT_ID)) return;
    // Same as Microsoft's snippet: if the main CDN fails, load the copy from the backup store.
    const first = addScript(PRIMARY_SRC, () => {
      first.remove();
      addScript(FALLBACK_SRC);
    });
  }, []);
  return null;
}
