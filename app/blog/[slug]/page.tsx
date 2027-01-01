import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { pageMeta, OG_IMAGE } from "../../lib/seo";
import { SITE_URL, BOOK_PATH, offers, aud } from "../../lib/content";
import { getPosts, getPost, formatDate } from "../../lib/blog";
import JsonLd from "../../components/JsonLd";
import CtaBand from "../../components/CtaBand";

export const dynamicParams = false;

export function generateStaticParams() {
  const posts = getPosts();
  // A static export needs at least one page here. With no posts yet, this one route renders the not found page.
  return posts.length ? posts.map((p) => ({ slug: p.slug })) : [{ slug: "none" }];
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const p = getPost(slug);
  if (!p) return {};
  const base = pageMeta(`/blog/${p.slug}`, p.title, p.description);
  return {
    ...base,
    openGraph: {
      title: p.title,
      description: p.description,
      url: `${SITE_URL}/blog/${p.slug}/`,
      siteName: "Mediawise Solutions",
      locale: "en_AU",
      type: "article",
      publishedTime: p.date ?? undefined,
      modifiedTime: p.updated ?? p.date ?? undefined,
      authors: [`${SITE_URL}/about/`],
      images: [OG_IMAGE],
    },
    ...(p.draft ? { robots: { index: false, follow: false } } : {}),
  };
}

export default async function BlogPost({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const p = getPost(slug);
  if (!p) notFound();
  const url = `${SITE_URL}/blog/${p.slug}/`;
  const offer = offers.find((o) => o.slug === p.offer);
  const others = getPosts().filter((o) => o.slug !== p.slug).slice(0, 3);

  return (
    <>
      {!p.draft && (
        <JsonLd data={{
          "@context": "https://schema.org",
          "@graph": [
            {
              "@type": "BlogPosting",
              "@id": `${url}#article`,
              headline: p.title,
              description: p.description,
              url,
              mainEntityOfPage: url,
              datePublished: p.date,
              dateModified: p.updated ?? p.date,
              inLanguage: "en-AU",
              image: `${SITE_URL}${OG_IMAGE.url}`,
              author: { "@id": `${SITE_URL}/#mitch-harris` },
              publisher: { "@id": `${SITE_URL}/#organization` },
              isPartOf: { "@id": `${SITE_URL}/blog/#blog` },
              ...(offer ? { about: { "@type": "Service", name: offer.name, url: `${SITE_URL}/automation/${offer.slug}/` } } : {}),
            },
            {
              "@type": "BreadcrumbList",
              itemListElement: [
                { "@type": "ListItem", position: 1, name: "Home", item: `${SITE_URL}/` },
                { "@type": "ListItem", position: 2, name: "Blog", item: `${SITE_URL}/blog/` },
                { "@type": "ListItem", position: 3, name: p.title, item: url },
              ],
            },
          ],
        }} />
      )}
      <section className="hero">
        <div className="container post-head">
          <p className="kicker"><Link href="/blog">Blog</Link></p>
          <h1>{p.title}</h1>
          <p className="post-meta">
            {p.draft ? <span className="draft-tag">Draft, not published</span> : <>By <Link href="/about">Mitch Harris</Link> · <time dateTime={p.date!}>{formatDate(p.date!)}</time></>}
            {p.updated && !p.draft && <> · Updated <time dateTime={p.updated}>{formatDate(p.updated)}</time></>}
            <span aria-hidden="true"> · </span>{p.readingMinutes} minute read
          </p>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <article className="prose" dangerouslySetInnerHTML={{ __html: p.html }} />

          {offer && (
            <aside className="post-offer" aria-label="Related automation build">
              <p className="eyebrow">Want this built for you?</p>
              <h2>{offer.name}</h2>
              <p>{offer.fixes} Fixed price {aud(offer.price)} plus GST, live in about {offer.weeks} weeks.</p>
              <div className="btn-row" style={{ marginTop: 24 }}>
                <a className="btn btn-primary" href={BOOK_PATH}>Book a 20 minute chat</a>
                <Link className="text-link" href={`/automation/${offer.slug}`}>See what&apos;s included</Link>
              </div>
            </aside>
          )}

          {others.length > 0 && (
            <nav className="post-more" aria-label="More articles">
              <h2>More articles</h2>
              <ul>
                {others.map((o) => <li key={o.slug}><Link href={`/blog/${o.slug}`}>{o.title}</Link></li>)}
              </ul>
            </nav>
          )}
        </div>
      </section>
      <CtaBand />
    </>
  );
}
