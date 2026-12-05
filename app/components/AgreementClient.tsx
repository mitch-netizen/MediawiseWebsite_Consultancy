"use client";
import { useEffect, useRef, useState } from "react";

const SITE_KEY = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY || "0x4AAAAAAGddt3PrXMRpsWU6";
type TurnstileApi = {
  render: (el: HTMLElement, o: { sitekey: string; action: string; callback: (t: string) => void; "expired-callback": () => void }) => string;
  reset: (id?: string) => void;
};
type Details = { business: string; contact: string; offer: string; price: number; carePlan: number; deposit: number; terms: string; more: string; signed?: boolean };
type Step = "loading" | "unavailable" | "invalid" | "gate" | "view" | "accept" | "done" | "locked";

const money = (n: number) => "$" + Math.round(n).toLocaleString("en-AU");

async function call(body: Record<string, unknown>) {
  const res = await fetch("/api/agreement", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  let data: Record<string, unknown> = {};
  try {
    data = await res.json();
  } catch {
    /* ignore */
  }
  return { status: res.status, data };
}

export default function AgreementClient() {
  const [token, setToken] = useState("");
  const [step, setStep] = useState<Step>("loading");
  const [business, setBusiness] = useState("");
  const [masked, setMasked] = useState("");
  const [details, setDetails] = useState<Details | null>(null);
  const [codeSent, setCodeSent] = useState(false);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [agreed, setAgreed] = useState(false);
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [cf, setCf] = useState("");
  const box = useRef<HTMLDivElement>(null);
  const widget = useRef<string | undefined>(undefined);

  useEffect(() => {
    const t = new URLSearchParams(window.location.search).get("t") || "";
    setToken(t);
    if (!/^[a-f0-9]{64}$/.test(t)) {
      setStep("invalid");
      return;
    }
    call({ op: "open", token: t }).then(({ data }) => {
      if (!data.ok) return setStep(data.error === "not_found" ? "invalid" : "unavailable");
      setBusiness(String(data.business || ""));
      setMasked(String(data.masked || ""));
      if (data.locked) return setStep("locked");
      if (data.signed) return setStep("done");
      setStep(data.hasMobile ? "gate" : "invalid");
    });
  }, []);

  // Turnstile widget whenever a code can be requested.
  useEffect(() => {
    if (!(step === "gate" || step === "view" || step === "accept") || !box.current) return;
    const w = window as unknown as { turnstile?: TurnstileApi };
    const draw = () => {
      if (w.turnstile && box.current && !box.current.hasChildNodes()) widget.current = w.turnstile.render(box.current, { sitekey: SITE_KEY, action: "agreement", callback: setCf, "expired-callback": () => setCf("") });
    };
    if (w.turnstile) return draw();
    const s = document.createElement("script");
    s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    s.async = true;
    s.onload = draw;
    document.head.appendChild(s);
  }, [step]);

  async function sendCode(purpose: "view" | "accept") {
    setMsg("");
    if (!cf) return setMsg("Please complete the check first.");
    setBusy(true);
    const { data } = await call({ op: "send", token, purpose, cf });
    setBusy(false);
    (window as unknown as { turnstile?: TurnstileApi }).turnstile?.reset(widget.current);
    setCf("");
    if (data.ok) {
      setCodeSent(true);
      setCode("");
      setMsg(`We have texted a 6 digit code to ${String(data.masked || masked)}. It lasts about 10 minutes.`);
    } else if (data.error === "blocked") setMsg("Too many codes have been sent for this link. Please call Mitch on 0409 265 711.");
    else setMsg("We could not send the text. Please try again, or call Mitch on 0409 265 711.");
  }

  async function verify() {
    setMsg("");
    setBusy(true);
    const { data } = await call({ op: "verify", token, code: code.trim() });
    setBusy(false);
    if (data.ok) {
      setDetails(data as unknown as Details);
      setCodeSent(false);
      setCode("");
      setMsg("");
      setStep((data as unknown as Details).signed ? "done" : "view");
    } else if (data.locked || data.error === "locked") setStep("locked");
    else setMsg("That code is not right. Check the text and try again.");
  }

  async function accept() {
    setMsg("");
    setBusy(true);
    const { data } = await call({ op: "accept", token, code: code.trim(), name, agreed });
    setBusy(false);
    if (data.ok || data.error === "already") setStep("done");
    else if (data.locked) setStep("locked");
    else if (data.error === "wrong_code") setMsg("That code is not right. Check the text and try again.");
    else setMsg("Something went wrong saving that. Nothing has been lost: please try again, or call Mitch on 0409 265 711.");
  }

  const check = SITE_KEY ? <div ref={box} style={{ margin: "12px 0" }} /> : null;
  const codeBox = (go: () => void, label: string) => (
    <div className="enq-q">
      <label htmlFor="code">6 digit code</label>
      <input id="code" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} />
      <button className="btn btn-primary" type="button" disabled={busy || code.length !== 6} onClick={go} style={{ marginTop: 12 }}>{label}</button>
    </div>
  );

  if (step === "loading") return <p>Loading…</p>;
  if (step === "invalid") return <div className="card"><h2 className="h3-style">This link is not working.</h2><p>It may be out of date or incomplete. Please reply to Mitch&apos;s email or call 0409 265 711 and he will sort it out.</p></div>;
  if (step === "unavailable") return <div className="card"><h2 className="h3-style">This page is not available right now.</h2><p>Your link is fine. Please try again in a few minutes, or call Mitch on 0409 265 711.</p></div>;
  if (step === "locked") return <div className="card"><h2 className="h3-style">This link is locked.</h2><p>Too many wrong codes were entered, to keep your proposal safe. Please call Mitch on 0409 265 711 and he will unlock it.</p></div>;
  if (step === "done") return <div className="card enq-done" role="status"><h2 className="h3-style">Thanks. This is accepted.</h2><p>Mitch will email you the deposit details shortly. Nothing else is needed from you right now.</p></div>;

  if (step === "gate")
    return (
      <div className="card">
        <h2 className="h3-style">Proposal for {business}</h2>
        <p>To keep this private, we will text a 6 digit code to your mobile ({masked}).</p>
        {!codeSent ? (
          <>
            {check}
            <button className="btn btn-primary" type="button" disabled={busy} onClick={() => sendCode("view")}>{busy ? "Sending…" : "Text me a code"}</button>
          </>
        ) : (
          <>
            {codeBox(verify, "Open my proposal")}
            <p style={{ marginTop: 12 }}><button className="btn" type="button" onClick={() => setCodeSent(false)}>Send a new code</button></p>
          </>
        )}
        {msg ? <p role="status">{msg}</p> : null}
      </div>
    );

  const d = details as Details;
  if (step === "view")
    return (
      <div className="card">
        <h2 className="h3-style">Proposal for {d.business}</h2>
        <p><strong>{d.offer || "Mediawise Solutions build"}</strong></p>
        <ul>
          <li>Setup: {money(d.price)} plus GST</li>
          {d.deposit ? <li>Deposit to start: {money(d.deposit)} plus GST</li> : null}
          <li>Balance on go live</li>
          {d.carePlan ? <li>Optional care plan: {money(d.carePlan)} a month plus GST, 3 month minimum</li> : null}
        </ul>
        <p>{d.terms}</p>
        <p>{d.more}</p>
        <p><a href="/terms/" target="_blank" rel="noopener">Read the full Automation Services Agreement terms</a></p>
        <button className="btn btn-primary" type="button" onClick={() => { setStep("accept"); setCodeSent(false); setMsg(""); }}>I want to accept</button>
      </div>
    );

  return (
    <div className="card">
      <h2 className="h3-style">Accept the proposal</h2>
      <label className="enq-opt"><input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} /> I have read the proposal and the agreement terms and I accept them for {d.business}. I am authorised to do this.</label>
      <div className="enq-q" style={{ marginTop: 12 }}>
        <label htmlFor="name">Type your full name</label>
        <input id="name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
      </div>
      {!codeSent ? (
        <>
          {check}
          <button className="btn btn-primary" type="button" disabled={busy || !agreed || name.trim().length < 3} onClick={() => sendCode("accept")}>{busy ? "Sending…" : "Text me a code to confirm"}</button>
        </>
      ) : (
        codeBox(accept, "Accept")
      )}
      {msg ? <p role="status">{msg}</p> : null}
    </div>
  );
}
