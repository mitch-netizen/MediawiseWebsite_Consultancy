// Cloudflare Pages Function for the agreement accept page (/agreement/?t=TOKEN).
// It makes and checks the 6 digit text codes itself (HMAC, nothing stored), and only talks to the Power Automate
// "F15 Agreement gateway" flow. The gateway URL and the code secret are Cloudflare Pages variables, never in the repo:
//   AGREEMENT_FLOW_URL, AGREEMENT_CODE_SECRET, TURNSTILE_SECRET
// Steps: open (masked mobile only) -> send (text code, Turnstile) -> verify (code opens the proposal)
//        -> send again for "accept" (a different code) -> accept (tick, typed name, code).

type Env = { AGREEMENT_FLOW_URL?: string; AGREEMENT_CODE_SECRET?: string; TURNSTILE_SECRET?: string };
type Ctx = { request: Request; env: Env };

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });

const ALLOWED_ORIGINS = ["https://mediawisesolutions.au", "https://www.mediawisesolutions.au"];
const WINDOW_MS = 5 * 60 * 1000; // a code lasts 5 to 10 minutes (this window and the one before)
const PURPOSES = ["view", "accept"] as const;
type Purpose = (typeof PURPOSES)[number];

const hostOk = (h: string) => ALLOWED_ORIGINS.some((o) => o === "https://" + h) || /^([a-z0-9-]+\.)?mediawisewebsite-consultancy\.pages\.dev$/.test(h);

async function hmac(secret: string, msg: string): Promise<ArrayBuffer> {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return crypto.subtle.sign("HMAC", key, new TextEncoder().encode(msg));
}

async function codeFor(secret: string, token: string, purpose: Purpose, window: number): Promise<string> {
  const b = new Uint8Array(await hmac(secret, `${token}|${purpose}|${window}`));
  const n = ((b[0] << 24) | (b[1] << 16) | (b[2] << 8) | b[3]) >>> 0;
  return String(n % 1000000).padStart(6, "0");
}

function same(a: string, b: string) {
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

async function codeOk(secret: string, token: string, purpose: Purpose, given: string) {
  if (!/^\d{6}$/.test(given)) return false;
  const w = Math.floor(Date.now() / WINDOW_MS);
  const [a, b] = [await codeFor(secret, token, purpose, w), await codeFor(secret, token, purpose, w - 1)];
  // Check both, so timing does not show which one matched.
  const r1 = same(a, given);
  const r2 = same(b, given);
  return r1 || r2;
}

async function turnstileOk(env: Env, token: string, request: Request) {
  if (!env.TURNSTILE_SECRET || !token || token.length > 2048) return false;
  try {
    const form = new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: token });
    const ip = request.headers.get("CF-Connecting-IP");
    if (ip) form.set("remoteip", ip);
    const v = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: form, signal: AbortSignal.timeout(10000) });
    const r = (await v.json()) as { success?: boolean; action?: string; hostname?: string };
    return !!r.success && r.action === "agreement" && !!r.hostname && hostOk(r.hostname);
  } catch {
    return false;
  }
}

async function gateway(env: Env, payload: Record<string, unknown>) {
  const res = await fetch(env.AGREEMENT_FLOW_URL as string, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(25000),
  });
  let data: Record<string, unknown> = {};
  try {
    data = (await res.json()) as Record<string, unknown>;
  } catch {
    /* no body */
  }
  return { status: res.status, data };
}

export async function onRequestPost({ request, env }: Ctx): Promise<Response> {
  const origin = request.headers.get("Origin") || "";
  const okOrigin = ALLOWED_ORIGINS.includes(origin) || /^https:\/\/([a-z0-9-]+\.)?mediawisewebsite-consultancy\.pages\.dev$/.test(origin);
  if (!okOrigin) return json({ ok: false }, 403);
  if (!env.AGREEMENT_FLOW_URL || !env.AGREEMENT_CODE_SECRET) return json({ ok: false, error: "not_configured" }, 503);

  const text = await request.text();
  if (text.length > 5000) return json({ ok: false }, 413);
  let d: { op?: string; token?: string; purpose?: string; code?: string; name?: string; agreed?: boolean; cf?: string };
  try {
    d = JSON.parse(text);
  } catch {
    return json({ ok: false }, 400);
  }
  const token = typeof d.token === "string" ? d.token : "";
  if (!/^[a-f0-9]{64}$/.test(token)) return json({ ok: false, error: "not_found" }, 404);
  const secret = env.AGREEMENT_CODE_SECRET;
  const purpose: Purpose = d.purpose === "accept" ? "accept" : "view";

  try {
    // 1. Open: only enough to show "we will text 04** *** 123". No proposal details yet.
    if (d.op === "open") {
      const g = await gateway(env, { action: "get", token });
      if (g.status !== 200) return json({ ok: false, error: "not_found" }, 404);
      const x = g.data;
      return json({ ok: true, business: x.business, masked: x.masked, hasMobile: x.hasMobile, locked: x.locked, signed: x.agreementStatus === "Signed" || x.stage === "Won" });
    }

    // 2. Send a text code (Turnstile checked so nobody can run up SMS costs).
    if (d.op === "send") {
      if (!(await turnstileOk(env, d.cf || "", request))) return json({ ok: false, error: "check_failed" }, 403);
      const w = Math.floor(Date.now() / WINDOW_MS);
      const code = await codeFor(secret, token, purpose, w);
      const g = await gateway(env, { action: "sendcode", token, code });
      if (g.status === 200) return json({ ok: true, masked: g.data.masked });
      return json({ ok: false, error: g.status === 429 ? "blocked" : "sms_failed" }, g.status === 429 ? 429 : 502);
    }

    // 3. Verify the viewing code, and only then hand over the proposal.
    if (d.op === "verify") {
      if (!(await codeOk(secret, token, "view", d.code || ""))) {
        const f = await gateway(env, { action: "fail", token });
        return json({ ok: false, error: "wrong_code", locked: !!f.data.locked }, 401);
      }
      const g = await gateway(env, { action: "get", token });
      if (g.status !== 200 || g.data.locked) return json({ ok: false, error: "locked" }, 423);
      const x = g.data;
      return json({ ok: true, business: x.business, contact: x.contact, offer: x.offer, price: x.price, carePlan: x.carePlan, deposit: x.deposit, terms: x.terms, more: x.more, signed: x.agreementStatus === "Signed" || x.stage === "Won" });
    }

    // 4. Accept: needs the tick, a typed name and a fresh "accept" code (a different code from the viewing one).
    if (d.op === "accept") {
      const name = (d.name || "").trim();
      if (!d.agreed || name.length < 3 || name.length > 120) return json({ ok: false, error: "invalid" }, 422);
      if (!(await codeOk(secret, token, "accept", d.code || ""))) {
        const f = await gateway(env, { action: "fail", token });
        return json({ ok: false, error: "wrong_code", locked: !!f.data.locked }, 401);
      }
      const g = await gateway(env, {
        action: "accept", token, name, agreed: true,
        ip: request.headers.get("CF-Connecting-IP") || "",
        ua: request.headers.get("User-Agent") || "",
      });
      return g.status === 200 ? json({ ok: true }) : json({ ok: false, error: g.status === 409 ? "already" : "save_failed" }, g.status === 409 ? 409 : 502);
    }
  } catch {
    return json({ ok: false, error: "gateway_error" }, 502);
  }
  return json({ ok: false, error: "bad_request" }, 400);
}
