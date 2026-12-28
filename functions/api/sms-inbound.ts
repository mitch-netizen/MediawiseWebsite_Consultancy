// Cloudflare Pages Function: Mobile Message's inbound SMS webhook (replies and opt outs) lands here.
// It checks the webhook signature, then passes the message on to flow F20 "SMS replies", which handles
// Mitch's YES or NO to a draft and notes a lead's reply on their pipeline row.
//
// Cloudflare Pages variables (Production and Preview are separate; changes apply on the next deployment):
//   MM_WEBHOOK_SECRET     the signing secret from Mobile Message, Settings, API
//   SMS_INBOUND_FLOW_URL  F20's HTTP trigger URL (a secret, never in the repo)
// Mobile Message signs each POST: X-MM-Signature is the lowercase hex HMAC SHA-256 of "{X-MM-Timestamp}.{raw body}".
// Anything not signed, or more than 5 minutes old, is refused. Mobile Message retries a failed delivery for about 4 hours.

type Env = { MM_WEBHOOK_SECRET?: string; SMS_INBOUND_FLOW_URL?: string };
type Ctx = { request: Request; env: Env };

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });

const MAX_AGE_SECONDS = 300;

async function hmacHex(secret: string, message: string): Promise<string> {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(message));
  return [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// Compares every character, so the time taken says nothing about how much of the signature matched.
function sameText(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

export async function onRequestPost({ request, env }: Ctx): Promise<Response> {
  if (!env.MM_WEBHOOK_SECRET || !env.SMS_INBOUND_FLOW_URL) return json({ ok: false, error: "not_configured" }, 503);

  const raw = await request.text();   // the signature covers the raw body, so read it before parsing
  if (raw.length > 20000) return json({ ok: false }, 413);

  const ts = request.headers.get("X-MM-Timestamp") || "";
  const sig = (request.headers.get("X-MM-Signature") || "").toLowerCase();
  const age = Math.abs(Date.now() / 1000 - Number(ts));
  if (!/^\d{9,11}$/.test(ts) || !(age <= MAX_AGE_SECONDS) || !/^[0-9a-f]{64}$/.test(sig)) return json({ ok: false }, 401);
  if (!sameText(await hmacHex(env.MM_WEBHOOK_SECRET, `${ts}.${raw}`), sig)) return json({ ok: false }, 401);

  try {
    JSON.parse(raw);
  } catch {
    return json({ ok: false }, 400);
  }

  // Mobile Message waits 5 seconds at most. The flow answers 202 straight away, so this is quick.
  try {
    const res = await fetch(env.SMS_INBOUND_FLOW_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: raw,
      signal: AbortSignal.timeout(4000),
    });
    return res.ok || res.status === 202 ? json({ ok: true }) : json({ ok: false, error: "flow_rejected", upstream: res.status }, 502);
  } catch {
    return json({ ok: false, error: "flow_unreachable" }, 502);
  }
}
