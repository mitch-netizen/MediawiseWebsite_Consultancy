// Campaign tags (utm_*) and ad click ids are kept for the browser session so they survive clicks between pages.
const KEY = "mw_utm";
const TAGS = ["utm_source", "utm_medium", "utm_campaign", "utm_content"] as const;

export type Utm = Partial<Record<(typeof TAGS)[number], string>>;

const clean = (v: string) => v.toLowerCase().replace(/[^a-z0-9_]/g, "").slice(0, 60);

export function readUtm(): Utm {
  if (typeof window === "undefined") return {};
  let tags: Utm = {};
  try {
    const params = new URLSearchParams(window.location.search);
    for (const k of TAGS) {
      const v = params.get(k);
      if (v) tags[k] = clean(v);
    }
    if (Object.keys(tags).length) sessionStorage.setItem(KEY, JSON.stringify(tags));
    else tags = JSON.parse(sessionStorage.getItem(KEY) || "{}");
  } catch {
    /* storage can be blocked; tracking and the form still work without tags */
  }
  return tags;
}
