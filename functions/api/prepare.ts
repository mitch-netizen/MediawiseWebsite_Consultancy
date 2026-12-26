// Cloudflare Pages Function: receives the pre-call questionnaire (/prepare/), checks it, and passes it to the Power Automate
// flow that adds the answers to the lead's pipeline row (matched on the email, and on the row id when the link has one).
// The flow address is a secret (it carries its own signature), so it lives only in the Cloudflare Pages environment
// variable PREPARE_FLOW_URL and never in the repo or the browser. Until it is set, the form answers not_configured.

type Env = { PREPARE_FLOW_URL?: string; TURNSTILE_SECRET?: string };
type Ctx = { request: Request; env: Env };

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });

const ALLOWED_ORIGINS = [
  "https://mediawisesolutions.au",
  "https://www.mediawisesolutions.au",
];

const hostOk = (h: string) => ALLOWED_ORIGINS.some((o) => o === "https://" + h) || /^([a-z0-9-]+\.)?mediawisewebsite-consultancy\.pages\.dev$/.test(h);

export async function onRequestPost({ request, env }: Ctx): Promise<Response> {
  const origin = request.headers.get("Origin") || "";
  // Allow the live site and Cloudflare preview addresses for this project.
  const okOrigin = ALLOWED_ORIGINS.includes(origin) || /^https:\/\/([a-z0-9-]+\.)?mediawisewebsite-consultancy\.pages\.dev$/.test(origin);
  if (!okOrigin) return json({ ok: false }, 403);

  const text = await request.text();
  if (text.length > 20000) return json({ ok: false }, 413);

  let data: { answers?: Record<string, unknown>; lead?: { id?: unknown; e?: unknown }; website?: string; token?: string };
  try {
    data = JSON.parse(text);
  } catch {
    return json({ ok: false }, 400);
  }

  // Honeypot filled: pretend it worked so bots move on.
  if (data.website) return json({ ok: true });

  const a = data.answers || {};
  const id = String(data.lead?.id || "");
  const email = String(data.lead?.e || "").trim().toLowerCase();
  if (!/^\d{0,9}$/.test(id) || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || typeof a !== "object" || Object.keys(a).length === 0) {
    return json({ ok: false, error: "invalid" }, 422);
  }

  // Turnstile (server side, fails closed): needs a secret, a sane token, success, the "enquiry" action and one of our hostnames.
  if (!env.TURNSTILE_SECRET) return json({ ok: false, error: "not_configured" }, 503);
  const token = typeof data.token === "string" ? data.token : "";
  if (!token || token.length > 2048) return json({ ok: false, error: "check_failed" }, 403);
  try {
    const form = new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: token });
    const ip = request.headers.get("CF-Connecting-IP");
    if (ip) form.set("remoteip", ip);
    const v = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form,
      signal: AbortSignal.timeout(10000),
    });
    // Cloudflare answers 400 with reason codes for bad secrets or tokens, so read the body either way.
    const vr = (await v.json()) as { success?: boolean; action?: string; hostname?: string; "error-codes"?: string[] };
    if (!vr.success || vr.action !== "prepare" || !vr.hostname || !hostOk(vr.hostname)) {
      // Cloudflare's reason codes (for example invalid-input-secret) are safe to return and make set up problems obvious.
      return json({ ok: false, error: "check_failed", detail: vr["error-codes"] || [], action: vr.action, hostname: vr.hostname }, 403);
    }
  } catch (e) {
    return json({ ok: false, error: "check_failed", detail: ["verify_exception"], message: String((e as Error)?.message || e) }, 403);
  }

  if (!env.PREPARE_FLOW_URL) return json({ ok: false, error: "not_configured" }, 503);

  const res = await fetch(env.PREPARE_FLOW_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lead: { id, email }, answers: a, receivedAt: new Date().toISOString() }),
  });
  return res.ok || res.status === 202 ? json({ ok: true }) : json({ ok: false, error: "flow_rejected", upstream: res.status }, 502);
}
