// Campaign tags in the page address, mapped to the hidden Jotform fields (source, campaign, ad).
export const UTM_FIELDS: Record<string, string> = {
  utm_source: "q9_textbox7",
  utm_campaign: "q10_textbox8",
  utm_content: "q11_textbox9",
};
const KEY = "mw_utm";

// Reads the tags from the address, or the ones saved earlier in this browser session.
// Tags are saved so they survive a click from the page an ad landed on to the page with the form.
export function captureUtm(): Record<string, string> {
  let tags: Record<string, string> = {};
  try {
    const params = new URLSearchParams(window.location.search);
    for (const k of Object.keys(UTM_FIELDS)) {
      const v = params.get(k);
      if (v) tags[k] = v.toLowerCase().replace(/[^a-z0-9_]/g, "").slice(0, 60);
    }
    if (Object.keys(tags).length) sessionStorage.setItem(KEY, JSON.stringify(tags));
    else tags = JSON.parse(sessionStorage.getItem(KEY) || "{}");
  } catch {
    /* storage can be blocked; the form still works without tags */
  }
  return tags;
}
