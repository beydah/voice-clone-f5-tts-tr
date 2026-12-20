# SEO Checklist (Traditional Search)

Signals for `search-audit` Step 3. Check each against fetched pages; never flag
something as missing until the crawl confirms it. Status values: Good / Needs
Attention / Missing.

## Crawl and index

- `robots.txt` present, no accidental `Disallow: /`, sitemap URL declared.
- `sitemap.xml` lists canonical, indexable, 200-status URLs only; lastmod honest.
- No accidental `noindex` (meta robots or `X-Robots-Tag`) on pages meant to rank.
- One canonical per page; self-referencing unless deliberately consolidating;
  canonical points to a 200 page, not to a redirect or noindex page.
- HTTPS everywhere; HTTP redirects to HTTPS in one hop; one host version (www or
  non-www) chosen.
- Redirect chains under 2 hops; no soft 404s; real 404 status for missing pages.
- Pagination and faceted URLs do not create crawl traps.
- Hreflang (multilingual sites): reciprocal, correct language-region codes,
  self-reference, `x-default`.

## On-page

| Signal | Target |
| --- | --- |
| Title | Unique, about 50-60 characters (pixel width matters more), primary topic early, written for clicks |
| Meta description | Unique, about 150-160 characters, benefit and call to action; Google may rewrite it |
| H1 | One per page, matches intent, consistent with the title |
| H2/H3 | Logical outline, descriptive, no keyword stuffing |
| URL | Short, readable, lowercase, hyphens, no session parameters |
| Images | Descriptive alt text, modern formats (WebP/AVIF), width/height set, lazy-load below the fold |
| Internal links | Descriptive anchor text, no orphan pages, key pages within 3 clicks |
| Open Graph / Twitter | `og:title`, `og:description`, `og:image` (about 1200x630) present |
| Viewport | `<meta name="viewport" content="width=device-width, initial-scale=1">` |

## Content quality (helpful-content standard)

- Page satisfies the search intent (informational, commercial, transactional, navigational).
- Original value: first-hand experience, data, examples; not thin or templated.
- Word count is a symptom, not a target; compare with top results for depth.
- Visible dates (published / updated) and honest freshness.
- No duplicate or near-duplicate pages competing for one query (cannibalisation).
- Readable: short paragraphs, subheadings, lists, tables where useful.
- Clear authorship and a way to contact the site (E-E-A-T, see GEO checklist).

## Performance and experience (state which tool is needed)

HTML fetch cannot measure these; name the tool instead of guessing:

- Core Web Vitals (field data, 75th percentile, mobile and desktop separately):
  LCP 2.5 s or less, INP 200 ms or less, CLS 0.1 or less. INP replaced FID in
  March 2024; do not report FID. Use PageSpeed Insights or the Chrome UX Report.
- Mobile rendering and usability, JavaScript-rendered content: URL Inspection in
  Search Console or a headless browser.
- Backlink profile and domain authority: a backlink tool; out of fetch scope.
- Indexing coverage and queries: Search Console.

## Technical extras

- Structured data valid (see `schema-markup.md`); several Google rich results
  (FAQ, HowTo, sitelinks search box and others) no longer exist, so do not
  recommend markup for them as a ranking or CTR fix.
- IndexNow (Bing and other participating engines, not Google) is optional for
  fast change notification; Bing Webmaster Tools is the Bing-side counterpart
  of Search Console.
- Security headers and no mixed content.
- Server-side or prerendered HTML contains the main content and links (not only
  client-rendered).
- Compression and caching headers; image sizes proportional to display size.
- Custom 404 page with navigation; no indexable internal search result pages.

## Scoring hints (1-10)

1-3: blocked from indexing or most pages lack titles/H1/canonicals. 4-5:
indexable but many duplicate or weak titles, thin pages. 6-7: sound foundation,
specific gaps. 8-9: clean technicals, strong content, minor refinements. 10:
model implementation. Details: `scoring-and-report.md`.

Last verified: 2026-12-06

Sources:
- https://web.dev/articles/vitals
- https://developers.google.com/search/updates
- https://developers.google.com/search/docs/appearance/ai-features
- https://www.indexnow.org/documentation

## Crawl procedure (moved from SKILL.md)

### Phase 2a: Homepage fetch and site discovery

Fetch the provided URL first. Prompt: "Return the complete raw HTML of this page including all meta tags, schema markup, heading structure, link elements, navigation menus, and body content."

From this response, extract the full site structure:
- **Navigation links**: Parse all links in `<nav>`, header, and footer elements
- **Internal links**: Any links pointing to the same domain
- Build a map of what pages exist: About, Team, Services, Case Studies/Portfolio, Blog, FAQ, Contact, etc.

Also fetch in parallel:
- `{domain}/robots.txt` — crawl directives and sitemap pointer
- `{domain}/sitemap.xml` — confirms pages that exist even if not in nav

### Phase 2b: Crawl key pages

Based on what you discovered in Phase 2a, fetch the key pages in parallel. Prioritize pages most relevant to the audit dimensions:

- **About / Team page** (E-E-A-T, author signals, credentials)
- **Services / Work page** (content depth, keyword coverage)
- **Case Studies / Portfolio page** (social proof, trust signals, content richness)
- **Blog / Resources page** (content strategy, AEO potential)
- **Contact page** (NAP data, local signals)
- **Any FAQ page** (AEO signals)

**Quick Audit**: Fetch the homepage plus up to 6 high-signal pages.

**Full Audit**: Crawl as many pages as the site has, with no arbitrary cap. Work through this priority order, but keep going until you've fetched every meaningful page:

1. About / Team / Our Story
2. Services / What We Do / Solutions
3. Case Studies / Portfolio / Work
4. Blog / Resources / Insights (index page + recent posts — fetch individual posts, not just the index)
5. Contact / Location
6. FAQ / Help
7. Individual service or product pages
8. All remaining pages discovered in the sitemap or via internal links that appear content-rich

For Full Audits, skip only pages that genuinely add no signal: Privacy Policy, Terms of Service, login/account pages, thank-you/confirmation pages, and paginated archive pages beyond page 2. Everything else is fair game — the more pages you crawl, the more accurate and specific your findings will be.

### Phase 2c: Handling inaccessible sites

If the primary URL fails to load: tell the user, ask them to confirm the URL is publicly accessible, and offer to proceed with a framework audit if they'd like general recommendations while they fix the access issue.

If secondary pages fail to load individually, note this in the findings but continue the audit with what you have.

---
