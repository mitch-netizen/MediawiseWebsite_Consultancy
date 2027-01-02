"use client";
// Website chat (Azure route). Talks to the Pages Function /api/chat, which holds the model key and the flow addresses.
// Hidden until /api/chat says it's on. Runs Cloudflare Turnstile once before the first message.
import { useEffect, useRef, useState } from "react";

const SITE_KEY = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY || "0x4AAAAAAGddt3PrXMRpsWU6";
type TurnstileApi = {
  render: (el: HTMLElement, o: { sitekey: string; action: string; size?: string; callback: (t: string) => void; "expired-callback": () => void }) => string;
  reset: (id?: string) => void;
};
type Turn = { role: "user" | "assistant"; content: string };

const GREETING = "Hi, I'm the Mediawise assistant, an AI. Ask me about marketing, sales or automation, or I can book you a free 20 minute chat with Mitch.";

// Turn plain links in a reply into safe links; everything else stays text.
function Linked({ text }: { text: string }) {
  const parts = text.split(/(https:\/\/[^\s)]+)/g);
  return (
    <>
      {parts.map((p, i) =>
        /^https:\/\//.test(p) ? (
          <a key={i} href={p.replace(/[.,]$/, "")} target={p.includes("mediawisesolutions.au") ? undefined : "_blank"} rel="noopener noreferrer">
            {p.replace(/[.,]$/, "")}
          </a>
        ) : (
          <span key={i}>{p}</span>
        ),
      )}
    </>
  );
}

export default function SiteChat() {
  const [enabled, setEnabled] = useState(false);
  const [standin, setStandin] = useState(false);
  const [open, setOpen] = useState(false);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");
  const [token, setToken] = useState("");
  const session = useRef("");
  const box = useRef<HTMLDivElement>(null);
  const widget = useRef<string | undefined>(undefined);
  const list = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch("/api/chat", { cache: "no-store" })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d?.enabled) {
          setEnabled(true);
          setStandin(!!d.standin);
        }
      })
      .catch(() => {});
  }, []);

  // Turnstile, once the panel is open and there's no session yet.
  useEffect(() => {
    if (!open || session.current || !box.current) return;
    const w = window as unknown as { turnstile?: TurnstileApi };
    const draw = () => {
      if (w.turnstile && box.current && !box.current.hasChildNodes()) {
        widget.current = w.turnstile.render(box.current, { sitekey: SITE_KEY, action: "chat", size: "flexible", callback: setToken, "expired-callback": () => setToken("") });
      }
    };
    if (w.turnstile) return draw();
    const s = document.createElement("script");
    s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    s.async = true;
    s.onload = draw;
    document.head.appendChild(s);
  }, [open]);

  useEffect(() => {
    list.current?.scrollTo({ top: list.current.scrollHeight, behavior: "smooth" });
  }, [turns, busy]);

  async function send() {
    const text = draft.trim();
    if (!text || busy || done) return;
    if (!session.current && !token) {
      setError("Please finish the quick check below first.");
      return;
    }
    setError("");
    const next: Turn[] = [...turns, { role: "user", content: text.slice(0, 800) }];
    setTurns(next);
    setDraft("");
    setBusy(true);
    try {
      const r = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session: session.current, token, messages: next }),
      });
      const d = await r.json().catch(() => null);
      if (!r.ok || !d?.ok) {
        setTurns(turns);
        setDraft(text);
        if (d?.error === "check_failed") {
          session.current = "";
          setToken("");
          (window as unknown as { turnstile?: TurnstileApi }).turnstile?.reset(widget.current);
          setError("The quick check didn't go through. Please try it again.");
        } else setError("Sorry, the chat isn't answering right now. You can book a chat on the contact page.");
        return;
      }
      if (d.session) session.current = d.session;
      setTurns([...next, { role: "assistant", content: String(d.reply || "") }]);
      if (d.done) setDone(true);
    } catch {
      setTurns(turns);
      setDraft(text);
      setError("Sorry, the chat isn't answering right now. You can book a chat on the contact page.");
    } finally {
      setBusy(false);
    }
  }

  if (!enabled) return null;

  return (
    <div className="site-chat">
      {open ? (
        <div className="site-chat-panel" role="dialog" aria-label="Chat with Mediawise">
          <div className="site-chat-head">
            <div>
              <p className="site-chat-title">Mediawise assistant</p>
              <p className="site-chat-sub">AI assistant{standin ? ", test mode" : ""}. Mitch replies to anything it can't answer.</p>
            </div>
            <button type="button" className="site-chat-close" onClick={() => setOpen(false)} aria-label="Close chat">
              ×
            </button>
          </div>
          <div className="site-chat-list" ref={list} aria-live="polite">
            <p className="site-chat-msg bot">{GREETING}</p>
            {turns.map((t, i) => (
              <p key={i} className={"site-chat-msg " + (t.role === "user" ? "me" : "bot")}>
                <Linked text={t.content} />
              </p>
            ))}
            {busy ? <p className="site-chat-msg bot site-chat-typing">Typing…</p> : null}
          </div>
          {!session.current ? <div className="site-chat-check" ref={box} /> : null}
          {error ? <p className="site-chat-error">{error}</p> : null}
          <form
            className="site-chat-form"
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
          >
            <label htmlFor="site-chat-input" className="sr-only">
              Your message
            </label>
            <input
              id="site-chat-input"
              value={draft}
              maxLength={800}
              onChange={(e) => setDraft(e.target.value)}
              placeholder={done ? "Chat finished" : "Ask a question…"}
              disabled={done}
              autoComplete="off"
            />
            <button type="submit" disabled={busy || done || !draft.trim()}>
              Send
            </button>
          </form>
          <p className="site-chat-note">
            Chats are handled by an AI model in Microsoft Azure. See our <a href="/privacy/">privacy policy</a>.
          </p>
        </div>
      ) : null}
      <button type="button" className="site-chat-button" onClick={() => setOpen(!open)} aria-expanded={open}>
        {open ? "Close chat" : "Chat with us"}
      </button>
    </div>
  );
}
