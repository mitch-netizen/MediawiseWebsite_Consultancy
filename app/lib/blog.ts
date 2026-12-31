import fs from "node:fs";
import path from "node:path";

// Blog posts live in content/blog as Markdown files with a short header block:
//
// ---
// title: How to set up invoice reminders in Xero
// description: One or two sentences for Google and social previews (aim for 120 to 155 characters).
// date: 2027-01-12        (the day it goes live; leave blank while it's a draft)
// updated:                (optional, the day a published post was last changed)
// offer: get-paid-faster  (optional, the automation build it relates to)
// ---
//
// The date is the real publish date. Never set it to a day in the past.
// A post with no date is a draft: it shows on preview builds (marked Draft, noindex) and never on the live site.

export type Post = {
  slug: string;
  title: string;
  description: string;
  date: string | null;
  updated: string | null;
  offer: string | null;
  draft: boolean;
  body: string;
  html: string;
  readingMinutes: number;
};

const DIR = path.join(process.cwd(), "content", "blog");
const LIVE_BRANCH = "website-rebuild";

// Drafts show in local dev and on Cloudflare preview builds of any branch except the live one.
export const SHOW_DRAFTS =
  process.env.NODE_ENV === "development" ||
  (!!process.env.CF_PAGES_BRANCH && process.env.CF_PAGES_BRANCH !== LIVE_BRANCH);

function parseFile(file: string): Post {
  const raw = fs.readFileSync(path.join(DIR, file), "utf8").replace(/\r\n/g, "\n");
  const m = raw.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  if (!m) throw new Error(`Blog post ${file} is missing its --- header block`);
  const meta: Record<string, string> = {};
  for (const line of m[1].split("\n")) {
    const i = line.indexOf(":");
    if (i > 0) meta[line.slice(0, i).trim()] = line.slice(i + 1).replace(/\s+#\s.*$/, "").trim().replace(/^"(.*)"$/, "$1");
  }
  const date = /^\d{4}-\d{2}-\d{2}$/.test(meta.date ?? "") ? meta.date : null;
  const updated = /^\d{4}-\d{2}-\d{2}$/.test(meta.updated ?? "") ? meta.updated : null;
  const body = m[2].trim();
  const words = body.split(/\s+/).length;
  return {
    slug: file.replace(/\.md$/, ""),
    title: meta.title ?? file,
    description: meta.description ?? "",
    date,
    updated,
    offer: meta.offer || null,
    draft: !date,
    body,
    html: markdownToHtml(body),
    readingMinutes: Math.max(1, Math.round(words / 220)),
  };
}

let cache: Post[] | null = null;

function allPosts(): Post[] {
  if (cache) return cache;
  const files = fs.existsSync(DIR) ? fs.readdirSync(DIR).filter((f) => f.endsWith(".md") && !f.startsWith("_")) : [];
  cache = files.map(parseFile);
  return cache;
}

// A post is visible when it has a publish date that has arrived (Brisbane time), or when drafts are shown.
function isLive(p: Post): boolean {
  if (!p.date) return false;
  const today = new Date(Date.now() + 10 * 3600 * 1000).toISOString().slice(0, 10);
  return p.date <= today;
}

export function getPosts(): Post[] {
  return allPosts()
    .filter((p) => isLive(p) || SHOW_DRAFTS)
    .map((p) => ({ ...p, draft: !isLive(p) }))
    .sort((a, b) => (b.date ?? "9999").localeCompare(a.date ?? "9999") || a.title.localeCompare(b.title));
}

export function getPublishedPosts(): Post[] {
  return getPosts().filter((p) => !p.draft);
}

export function getPost(slug: string): Post | undefined {
  return getPosts().find((p) => p.slug === slug);
}

export function formatDate(iso: string): string {
  return new Date(`${iso}T00:00:00+10:00`).toLocaleDateString("en-AU", { day: "numeric", month: "long", year: "numeric", timeZone: "Australia/Brisbane" });
}

// A small Markdown renderer for the posts, so the site needs no extra packages.
// Handles ## and ### headings, paragraphs, - and 1. lists, > quotes, **bold**, _italic_, `code` and [links](/path/).
function escapeHtml(s: string): string {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function inline(s: string): string {
  let out = escapeHtml(s);
  out = out.replace(/`([^`]+)`/g, "<code>$1</code>");
  out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  out = out.replace(/(^|[\s(])_([^_]+)_(?=[\s).,;:!?]|$)/g, "$1<em>$2</em>");
  out = out.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_m, text: string, href: string) => {
    const external = /^https?:\/\//.test(href);
    return external
      ? `<a href="${href}" target="_blank" rel="noopener noreferrer">${text}<span class="sr-only"> (opens in a new tab)</span></a>`
      : `<a href="${href}">${text}</a>`;
  });
  return out;
}

function slugify(s: string): string {
  return s.toLowerCase().replace(/<[^>]+>/g, "").replace(/&[a-z]+;/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

export function markdownToHtml(md: string): string {
  const lines = md.split("\n");
  const html: string[] = [];
  let para: string[] = [];
  // Cast so TypeScript doesn't narrow it to null (it is changed inside the flush helpers).
  let list = null as { type: "ul" | "ol"; items: string[] } | null;
  let quote: string[] = [];

  const flushPara = () => { if (para.length) { html.push(`<p>${inline(para.join(" "))}</p>`); para = []; } };
  const flushList = () => { if (list) { html.push(`<${list.type}>${list.items.map((i) => `<li>${inline(i)}</li>`).join("")}</${list.type}>`); list = null; } };
  const flushQuote = () => { if (quote.length) { html.push(`<blockquote><p>${inline(quote.join(" "))}</p></blockquote>`); quote = []; } };
  const flushAll = () => { flushPara(); flushList(); flushQuote(); };

  for (const rawLine of lines) {
    const line = rawLine.trimEnd();
    let m: RegExpMatchArray | null;
    if (!line.trim()) { flushAll(); continue; }
    if ((m = line.match(/^(#{2,3})\s+(.*)$/))) {
      flushAll();
      const level = m[1].length;
      const text = inline(m[2]);
      html.push(`<h${level} id="${slugify(text)}">${text}</h${level}>`);
      continue;
    }
    if ((m = line.match(/^\s*[-*]\s+(.*)$/))) {
      flushPara(); flushQuote();
      if (!list || list.type !== "ul") { flushList(); list = { type: "ul", items: [] }; }
      list.items.push(m[1]);
      continue;
    }
    if ((m = line.match(/^\s*\d+\.\s+(.*)$/))) {
      flushPara(); flushQuote();
      if (!list || list.type !== "ol") { flushList(); list = { type: "ol", items: [] }; }
      list.items.push(m[1]);
      continue;
    }
    if ((m = line.match(/^>\s?(.*)$/))) {
      flushPara(); flushList();
      quote.push(m[1]);
      continue;
    }
    if (list && /^\s{2,}\S/.test(rawLine)) { list.items[list.items.length - 1] += ` ${line.trim()}`; continue; }
    flushList(); flushQuote();
    para.push(line.trim());
  }
  flushAll();
  return html.join("\n");
}
