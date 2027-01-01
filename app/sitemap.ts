import type { MetadataRoute } from "next";
export const dynamic = "force-static";
import { SITE_URL, offers, areas } from "./lib/content";
import { getPublishedPosts } from "./lib/blog";

// The day the site's pages last changed in a way that matters to search. Update it when page content changes,
// not on every build, so Google keeps trusting these dates.
const PAGES_UPDATED = "2026-12-30";

export default function sitemap(): MetadataRoute.Sitemap {
  const posts = getPublishedPosts();
  const entry = (path: string, priority: number, changeFrequency: "weekly" | "monthly" = "monthly", lastModified = PAGES_UPDATED) => ({
    url: `${SITE_URL}${path}/`.replace(/\/\/$/, "/"),
    lastModified: new Date(`${lastModified}T00:00:00+10:00`),
    changeFrequency,
    priority,
  });
  return [
    entry("", 1, "weekly"),
    ...areas.map((a) => entry(`/services/${a.slug}`, 0.9)),
    entry("/automation", 0.8),
    ...offers.map((o) => entry(`/automation/${o.slug}`, 0.7)),
    entry("/how-it-works", 0.8),
    entry("/who-its-for", 0.7),
    entry("/about", 0.8),
    entry("/pricing", 0.7),
    entry("/contact", 0.6),
    ...(posts.length ? [entry("/blog", 0.7, "weekly", posts[0].date!)] : []),
    ...posts.map((p) => entry(`/blog/${p.slug}`, 0.6, "monthly", p.updated ?? p.date!)),
    entry("/support", 0.3),
    entry("/privacy", 0.3, "monthly", "2026-12-29"),
    entry("/terms", 0.3),
  ];
}
