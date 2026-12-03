"use client";
import { useEffect, useRef, useState } from "react";
import { cleanMobile } from "../lib/enquiry";
import { ONBOARD_ABOUT, ONBOARD_QUESTIONS, type OQ } from "../lib/onboarding";

type Answers = Record<string, string | string[]>;
const SITE_KEY = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY || "0x4AAAAAAGddt3PrXMRpsWU6";
type TurnstileApi = { render: (el: HTMLElement, o: { sitekey: string; action: string; callback: (t: string) => void; "expired-callback": () => void }) => void };

export default function OnboardingForm() {
  const [answers, setAnswers] = useState<Answers>({});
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

  function validate() {
    const errs: Record<string, string> = {};
    for (const q of [...ONBOARD_ABOUT, ...ONBOARD_QUESTIONS]) {
      const a = answers[q.id];
      if (q.type === "multi") {
        if (!q.optional && (!Array.isArray(a) || a.length === 0)) errs[q.id] = "Pick at least one.";
      } else if (!a || !String(a).trim()) {
        if (!q.optional) errs[q.id] = "Required.";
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
    const sent: Answers = { ...answers, mobile: cleanMobile(String(answers.mobile)) || String(answers.mobile) };
    try {
      const res = await fetch("/api/onboarding", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers: sent, website: honey, token }),
      });
      setStatus(res.ok ? "done" : "failed");
    } catch {
      setStatus("failed");
    }
  }

  if (status === "done") {
    return (
      <div className="card enq-done" role="status">
        <h2 className="h3-style">Thanks, {String(answers.first || "")}. That&apos;s onboarding in.</h2>
        <p>I&apos;ll check it over and email you if I need access to anything else. Otherwise I&apos;ll be in touch about kickoff.</p>
      </div>
    );
  }

  const field = (q: OQ) => {
    const err = errors[q.id];
    const id = `q-${q.id}`;
    return (
      <div className="enq-q" key={q.id} id={id}>
        {q.type === "multi" ? (
          <fieldset aria-invalid={!!err}>
            <legend>{q.label}</legend>
            {q.hint ? <p style={{ margin: "0 0 8px", fontSize: "0.95em" }}>{q.hint}</p> : null}
            <div className="enq-opts">
              {(q.options || []).map((o) => (
                <label className="enq-opt" key={o}>
                  <input type="checkbox" name={q.id} checked={((answers[q.id] as string[]) || []).includes(o)} onChange={() => toggle(q.id, o)} />
                  <span>{o}</span>
                </label>
              ))}
            </div>
          </fieldset>
        ) : q.type === "select" ? (
          <fieldset aria-invalid={!!err}>
            <legend>{q.label}</legend>
            <div className="enq-opts">
              {(q.options || []).map((o) => (
                <label className="enq-opt" key={o}>
                  <input type="radio" name={q.id} checked={answers[q.id] === o} onChange={() => set(q.id, o)} />
                  <span>{o}</span>
                </label>
              ))}
            </div>
          </fieldset>
        ) : (
          <>
            <label htmlFor={`${id}-input`}>{q.label}{q.optional ? " (optional)" : ""}</label>
            {q.hint ? <p style={{ margin: "0 0 8px", fontSize: "0.95em" }}>{q.hint}</p> : null}
            {q.type === "textarea" ? (
              <textarea id={`${id}-input`} rows={3} value={(answers[q.id] as string) || ""} onChange={(e) => set(q.id, e.target.value)} aria-invalid={!!err} />
            ) : (
              <input
                id={`${id}-input`}
                type={q.type === "datetime" ? "datetime-local" : q.type}
                autoComplete={q.autoComplete}
                value={(answers[q.id] as string) || ""}
                onChange={(e) => set(q.id, e.target.value)}
                aria-invalid={!!err}
              />
            )}
          </>
        )}
        {err ? <p className="enq-err">{err}</p> : null}
      </div>
    );
  };

  return (
    <form className="enquiry" onSubmit={onSubmit} noValidate>
      <h2 className="h3-style">About you</h2>
      {ONBOARD_ABOUT.map(field)}
      <h2 className="h3-style" style={{ marginTop: 40 }}>Setting up</h2>
      {ONBOARD_QUESTIONS.map(field)}
      <div className="enq-honey" aria-hidden="true">
        <label>Leave this empty<input tabIndex={-1} autoComplete="off" value={honey} onChange={(e) => setHoney(e.target.value)} /></label>
      </div>
      {SITE_KEY ? <div className="enq-q" id="q-check"><div ref={box} />{errors.check ? <p className="enq-err">{errors.check}</p> : null}</div> : null}
      {status === "failed" ? <p className="enq-err" role="alert">Something went wrong sending that. Please try again, or email me directly.</p> : null}
      <button className="btn btn-primary" type="submit" disabled={status === "sending"}>{status === "sending" ? "Sending…" : "Send onboarding details"}</button>
    </form>
  );
}
