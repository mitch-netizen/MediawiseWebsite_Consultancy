import { SITE_URL } from "../lib/content";

export const dynamic = "force-static";

// Search engines and AI assistants are all welcome to read and cite this site.
const aiAgents = [
  "GPTBot", "OAI-SearchBot", "ChatGPT-User",
  "ClaudeBot", "Claude-SearchBot", "Claude-User", "anthropic-ai",
  "PerplexityBot", "Perplexity-User",
  "Google-Extended", "Googlebot", "Bingbot",
  "Applebot", "Applebot-Extended",
  "DuckAssistBot", "MistralAI-User", "CCBot", "Meta-ExternalAgent",
];

// Content Signals (https://contentsignals.org): how the site may be used once read.
// search: search indexes and results. ai-input: AI answers that quote or cite pages.
// ai-train: training AI models. All yes, so the site can be found and recommended.
// Each group carries the line, because a crawler only reads the group that names it.
const contentSignal = "Content-Signal: search=yes, ai-input=yes, ai-train=yes";

// Built by hand because Next's robots metadata has no field for Content-Signal.
export function GET() {
  const groups = [...aiAgents, "*"].map(
    (agent) => `User-Agent: ${agent}\n${contentSignal}\nAllow: /\n`,
  );
  const body = [
    ...groups,
    `Host: ${SITE_URL}\nSitemap: ${SITE_URL}/sitemap.xml\n`,
  ].join("\n");
  return new Response(body, {
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}
