import type { Metadata } from "next";
import Link from "next/link";
import { pageMeta } from "../lib/seo";
import { SITE_URL } from "../lib/content";
import { getPosts, formatDate } from "../lib/blog";
import JsonLd from "../components/JsonLd";
import CtaBand from "../components/CtaBand";

const TITLE = "Blog: Plain Advice for Regional Business Owners";
const DESCRIPTION = "Practical articles on getting more from your enquiries, quotes, invoices and numbers, written by Mitch Harris for established regional businesses.";

export const metadata: Metadata = {
  ...pageMeta("/blog", TITLE, DESCRIPTION),
  alternates: { canonical: `${SITE_URL}/blog`, types: { "application/rss+xml": `${SITE_URL}/blog/rss.xml` } },
};

export default function Blog() {
  const posts = getPosts();
  const live = posts.filter((p) => !p.draft);
  return (
    <>
      <JsonLd data={{
        "@context": "https://schema.org",
        "@graph": [
          {
            "@type": "Blog",
            "@id": `${SITE_URL}/blog/#blog`,
            url: `${SITE_URL}/blog/`,
            name: "Mediawise Solutions blog",
            description: DESCRIPTION,
            inLanguage: "en-AU",
            publisher: { "@id": `${SITE_URL}/#organization` },
            author: { "@id": `${SITE_URL}/#mitch-harris` },
            blogPost: live.map((p) => ({ "@type": "BlogPosting", headline: p.title, url: `${SITE_URL}/blog/${p.slug}/`, datePublished: p.date })),
          },
          {
            "@type": "BreadcrumbList",
            itemListElement: [
              { "@type": "ListItem", position: 1, name: "Home", item: `${SITE_URL}/` },
              { "@type": "ListItem", position: 2, name: "Blog", item: `${SITE_URL}/blog/` },
            ],
          },
        ],
      }} />
      <section className="hero">
        <div className="container">
          <p className="kicker">Blog</p>
          <h1>Plain advice on the work behind the work.</h1>
          <p className="lead">Enquiries, quotes, invoices, onboarding and the numbers that tell you how it&apos;s going. Written for owners and managers of established regional businesses.</p>
        </div>
      </section>

      <section className="section">
        <div className="container">
          {posts.length === 0 ? (
            <p className="muted">The first articles are on their way.</p>
          ) : (
            <ul className="post-list">
              {posts.map((p) => (
                <li key={p.slug} className="post-item">
                  <p className="post-meta">
                    {p.draft ? <span className="draft-tag">Draft, not published</span> : <time dateTime={p.date!}>{formatDate(p.date!)}</time>}
                    <span aria-hidden="true"> · </span>{p.readingMinutes} minute read
                  </p>
                  <h2><Link href={`/blog/${p.slug}`}>{p.title}</Link></h2>
                  <p className="muted">{p.description}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
      <CtaBand />
    </>
  );
}
