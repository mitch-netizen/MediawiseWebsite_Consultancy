"use client";
import { useEffect, useRef, useState } from "react";
import { BOOKING_URL } from "../lib/content";
import { readUtm } from "../lib/utm";
import { track } from "../lib/track";
import { ABOUT_YOU, PREP_QUESTIONS, QUESTIONS, YES_NO, cleanMobile, visible, type Q } from "../lib/enquiry";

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

// variant "enquiry" (default): the short form whose job is to get the 20 minute chat booked. It creates the pipeline
// row, then the thank you screen opens the calendar.
// variant "prepare": the questionnaire sent before the call (/prepare/?id=<pipeline id>&e=<email>), so the call is well used.
// firstFix: on an offer page, the "fixed first" answer starts on that offer (people can still change it).
// leadEmail: for "prepare" shown straight after an enquiry, the email they just gave (the link's ?e= is used otherwise).
export default function EnquiryForm({ firstFix, variant = "enquiry", leadEmail }: { firstFix?: string; variant?: "enquiry" | "prepare"; leadEmail?: string } = {}) {
  const prep = variant === "prepare";
  const about = prep ? [] : ABOUT_YOU;
  const questions = prep ? PREP_QUESTIONS : QUESTIONS;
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
      if (w.turnstile && box.current && !box.current.hasChildNodes()) w.turnstile.render(box.current, { sitekey: SITE_KEY, action: prep ? "prepare" : "enquiry", callback: setToken, "expired-callback": () => setToken("") });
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
  }, [prep]);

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
    for (const q of [...about, ...questions]) {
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
    for (const q of [...about, ...questions]) if (visible(q, answers)) sent[q.id] = answers[q.id];
    if (!prep) sent.mobile = cleanMobile(String(answers.mobile)) || String(answers.mobile);
    let lead = { id: "", e: "" };
    try {
      const u = new URLSearchParams(window.location.search);
      lead = { id: leadEmail ? "" : (u.get("id") || "").slice(0, 12), e: (leadEmail || u.get("e") || "").slice(0, 200) };
    } catch {
      /* ignore */
    }
    try {
      const res = await fetch(prep ? "/api/prepare" : "/api/enquiry", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(prep ? { answers: sent, lead, website: honey, token } : { answers: sent, tracking: trackingDetails(), website: honey, token }),
      });
      // A filled honeypot gets a fake OK from the API, so it never counts as a lead or questionnaire.
      if (res.ok && !honey) track(prep ? "questionnaire_submit" : "generate_lead");
      setStatus(res.ok ? "done" : "failed");
    } catch {
      setStatus("failed");
    }
  }

  if (status === "done" && prep) {
    return (
      <div className="card enq-done" role="status">
        <h2 className="h3-style">Thanks, that&apos;s everything.</h2>
        <p>I&apos;ll read through it before we talk, so we can spend the 20 minutes on what matters to you.</p>
      </div>
    );
  }

  if (status === "done") {
    // 29 Dec: one booking path. The calendar opens right here under the form, so people never leave the site.
    // 31 Dec: the calendar is HubSpot meetings. Name and email carry over from the form, and its own form asks the
    // pre-call questions, so there's no questionnaire email after booking.
    const name = String(answers.name || "").trim();
    const calendar = `${BOOKING_URL}?embed=true&firstName=${encodeURIComponent(name.split(" ")[0] || "")}` +
      `&lastName=${encodeURIComponent(name.split(" ").slice(1).join(" "))}&email=${encodeURIComponent(String(answers.email || "").trim())}`;
    return (
      <div className="card enq-done" role="status">
        <h2 className="h3-style">Thanks, {String(answers.name || "").split(" ")[0]}. Now pick a time.</h2>
        <p>Choose a time for your 20 minute chat below. It asks a few quick questions as you book, so we can spend the 20 minutes on what matters to you.</p>
        <iframe
          className="enq-calendar"
          src={calendar}
          title="Pick a time for your 20 minute chat"
          loading="lazy"
          style={{ width: "100%", height: 1100, border: 0, borderRadius: 12, background: "#fff", marginTop: 8 }}
        />
        <p className="muted small" style={{ marginTop: 12 }}>
          Calendar not showing? <a href={calendar.replace("embed=true&", "")}>Open it here</a> instead.
        </p>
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
      {prep ? null : <h2 className="h3-style">About you</h2>}
      {about.map(field)}
      <h2 className="h3-style" style={{ marginTop: prep ? 0 : 40 }}>About the business</h2>
      {questions.filter((q) => visible(q, answers)).map((q, i, shown) => (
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
        {status === "sending" ? "Sending…" : prep ? "Send my answers" : "Next: pick a time"}
      </button>
    </form>
  );
}
