"use client";
import { useEffect, useRef, useState } from "react";
import { BOOKING_URL } from "../lib/content";
import { readUtm } from "../lib/utm";
import { track } from "../lib/track";
import { ABOUT_YOU, QUESTIONS, YES_NO, cleanMobile, visible, type Q } from "../lib/enquiry";

type Answers = Record<string, string | string[]>;

// Cloudflare Turnstile (free spam check). The site key is public by design (the secret key lives only in Cloudflare Pages).
const SITE_KEY = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY || "0x4AAAAAAGddt3PrXMRpsWU6";
type TurnstileApi = { render: (el: HTMLElement, o: { sitekey: string; action: string; callback: (t: string) => void; "expired-callback": () => void }) => void };

// Hidden details sent with every enquiry: campaign tags, the Google client id (so the lead can be tied to the
// visit in GA4), the page they came from and any referral code in the address (?ref=).
function trackingDetails() {
  const utm = readUtm();
  let gaClientId = "";
  try {
    const m = document.cookie.match(/(?:^|;\s*)_ga=GA\d\.\d\.(\d+\.\d+)/);
    if (m) gaClientId = m[1];
  } catch {
    /* cookies can be blocked */
  }
  let ref = "";
  try {
    ref = (new URLSearchParams(window.location.search).get("ref") || "").slice(0, 60);
  } catch {
    /* ignore */
  }
  return { ...utm, ga_client_id: gaClientId, ref, landing_page: window.location.pathname, referrer: document.referrer.slice(0, 200) };
}

// firstFix: on an offer page, the "fixed first" answer starts on that offer (people can still change it).
export default function EnquiryForm({ firstFix }: { firstFix?: string } = {}) {
  const [answers, setAnswers] = useState<Answers>(firstFix ? { first_fix: firstFix } : {});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [status, setStatus] = useState<"idle" | "sending" | "done" | "failed">("idle");
  const [honey, setHoney] = useState("");
  const [token, setToken] = useState("");
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!SITE_KEY || !box.current) return;
    const w = window as unknown as { turnstile?: TurnstileApi };
    const draw = () => {
      if (w.turnstile && box.current && !box.current.hasChildNodes()) w.turnstile.render(box.current, { sitekey: SITE_KEY, action: "enquiry", callback: setToken, "expired-callback": () => setToken("") });
    };
    if (w.turnstile) {
      draw();
      return;
    }
    const s = document.createElement("script");
    s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    s.async = true;
    s.onload = draw;
    document.head.appendChild(s);
  }, []);

  const set = (id: string, v: string | string[]) => {
    setAnswers((a) => ({ ...a, [id]: v }));
    setErrors((e) => ({ ...e, [id]: "" }));
  };

  const toggle = (id: string, opt: string) => {
    const cur = (answers[id] as string[]) || [];
    set(id, cur.includes(opt) ? cur.filter((o) => o !== opt) : [...cur, opt]);
  };

  function validate(): Record<string, string> {
    const errs: Record<string, string> = {};
    for (const q of [...ABOUT_YOU, ...QUESTIONS]) {
      if (!visible(q, answers)) continue;
      const a = answers[q.id];
      if (q.type === "multi") {
        if (!Array.isArray(a) || a.length === 0) errs[q.id] = "Pick at least one.";
      } else if (!a || !String(a).trim()) {
        errs[q.id] = "Required.";
      } else if (q.id === "email" && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(a))) {
        errs[q.id] = "Enter a valid email address.";
      } else if (q.id === "mobile" && !cleanMobile(String(a))) {
        errs[q.id] = "Enter an Australian mobile, like 0412 345 678.";
      }
    }
    return errs;
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs = validate();
    if (SITE_KEY && !token) errs.check = "Please complete the check below.";
    setErrors(errs);
    if (Object.keys(errs).length) {
      document.getElementById(`q-${Object.keys(errs)[0]}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    setStatus("sending");
    // Only answers that were shown are sent, so hidden follow-ups never carry stale answers.
    const sent: Answers = {};
    for (const q of [...ABOUT_YOU, ...QUESTIONS]) if (visible(q, answers)) sent[q.id] = answers[q.id];
    sent.mobile = cleanMobile(String(answers.mobile)) || String(answers.mobile);
    try {
      const res = await fetch("/api/enquiry", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers: sent, tracking: trackingDetails(), website: honey, token }),
      });
      if (res.ok) track("generate_lead");
      setStatus(res.ok ? "done" : "failed");
    } catch {
      setStatus("failed");
    }
  }

  if (status === "done") {
    return (
      <div className="card enq-done" role="status">
        <h2 className="h3-style">Got it. Thanks, {String(answers.name || "").split(" ")[0]}.</h2>
        <p>I&apos;ll read this and reply by email shortly. If you&apos;d rather lock in a time now, grab a 20 minute chat.</p>
        <a className="btn btn-primary" href={BOOKING_URL} target="_blank" rel="noopener noreferrer">Book a 20 minute chat<span className="sr-only"> (opens in a new tab)</span></a>
      </div>
    );
  }

  const field = (q: Q) => {
    const err = errors[q.id];
    const id = `q-${q.id}`;
    return (
      <div className="enq-q" key={q.id} id={id}>
        {q.type === "text" || q.type === "email" || q.type === "tel" ? (
          <>
            <label htmlFor={`${id}-input`}>{q.label}</label>
            <input
              id={`${id}-input`}
              type={q.type}
              autoComplete={q.autoComplete}
              inputMode={q.type === "tel" ? "tel" : undefined}
              value={(answers[q.id] as string) || ""}
              onChange={(e) => set(q.id, e.target.value)}
              aria-invalid={!!err}
              aria-describedby={err ? `${id}-err` : undefined}
            />
          </>
        ) : (
          <fieldset aria-invalid={!!err} aria-describedby={err ? `${id}-err` : undefined}>
            <legend>{q.label}</legend>
            <div className={q.type === "yesno" ? "enq-opts enq-yn" : "enq-opts"}>
              {(q.type === "yesno" ? YES_NO : q.options || []).map((o) => (
                <label className="enq-opt" key={o}>
                  <input
                    type={q.type === "multi" ? "checkbox" : "radio"}
                    name={q.id}
                    checked={q.type === "multi" ? ((answers[q.id] as string[]) || []).includes(o) : answers[q.id] === o}
                    onChange={() => (q.type === "multi" ? toggle(q.id, o) : set(q.id, o))}
                  />
                  <span>{o}</span>
                </label>
              ))}
            </div>
          </fieldset>
        )}
        {err ? <p className="enq-err" id={`${id}-err`}>{err}</p> : null}
      </div>
    );
  };

  return (
    <form className="enquiry" onSubmit={onSubmit} noValidate>
      <h2 className="h3-style">About you</h2>
      {ABOUT_YOU.map(field)}
      <h2 className="h3-style" style={{ marginTop: 40 }}>About the business</h2>
      {QUESTIONS.filter((q) => visible(q, answers)).map((q, i, shown) => (
        q.section && q.section !== shown[i - 1]?.section ? (
          <div key={`s-${q.section}`}>
            <h3 className="enq-section">{q.section}</h3>
            {field(q)}
          </div>
        ) : field(q)
      ))}
      {/* Honeypot: people never see this, bots tend to fill it in. */}
      <div className="enq-honey" aria-hidden="true">
        <label>Leave this empty<input tabIndex={-1} autoComplete="off" value={honey} onChange={(e) => setHoney(e.target.value)} /></label>
      </div>
      {SITE_KEY ? <div className="enq-q" id="q-check"><div ref={box} />{errors.check ? <p className="enq-err">{errors.check}</p> : null}</div> : null}
      {status === "failed" ? (
        <p className="enq-err" role="alert">Something went wrong sending that. Please try again, or email me directly.</p>
      ) : null}
      <button className="btn btn-primary" type="submit" disabled={status === "sending"}>
        {status === "sending" ? "Sending…" : "Send my enquiry"}
      </button>
    </form>
  );
}
