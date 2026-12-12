# GEO Checklist (Generative Engine Optimization)

GEO means being retrievable, understandable and citable by AI answer systems
(Google AI Overviews and AI Mode, ChatGPT search, Perplexity, Gemini, Copilot).
There is no guaranteed ranking lever; these are evidence-based readiness
signals. Do not promise citations.

## 1. Access for AI crawlers

- `robots.txt` policy is deliberate per bot. Distinguish training bots from
  search/retrieval bots and from user-triggered fetchers (table below).
  Blocking a search bot removes the site from that engine's answers and
  citations; blocking a training bot does not. Verify bot names in each
  vendor's documentation before writing rules; they change.
- Key content is in the initial HTML response; many AI crawlers do not execute
  JavaScript (practical guidance, not a vendor guarantee).
- No blanket WAF or bot-challenge that blocks legitimate crawlers; pages return
  200 without login or interstitial.
- Fast, stable responses; no heavy pop-ups hiding main content.

### Known AI user agents (verified 2026-12-06)

| Vendor | User agent | Role | robots.txt |
| --- | --- | --- | --- |
| OpenAI | GPTBot | Training of generative models | Honored; disallow opts out of training |
| OpenAI | OAI-SearchBot | ChatGPT search results | Honored; disallowed sites do not appear in ChatGPT search answers (may still show as links) |
| OpenAI | ChatGPT-User | User-initiated actions (page visits, GPT Actions); not automatic crawling | OpenAI states robots.txt rules may not apply |
| Anthropic | ClaudeBot | Training data collection | Honored |
| Anthropic | Claude-SearchBot | Search indexing for result quality | Honored |
| Anthropic | Claude-User | User-requested page access | Honored |
| Perplexity | PerplexityBot | Search index; stated not used for foundation-model training | Honored; Perplexity recommends allowing it to appear |
| Perplexity | Perplexity-User | User-initiated visits | Generally ignores robots.txt |
| Google | Google-Extended | robots.txt token only (no own user agent): controls use of crawled content for training future Gemini-family generative models and for grounding outside Search | Honored; does not affect Search inclusion or ranking |
| Google | Googlebot | Search indexing, also feeds AI Overviews and AI Mode | Honored; use `nosnippet` / snippet controls to limit AI feature use |
| Apple | Applebot | Search for Spotlight, Siri, Safari; data may also support Apple AI answers | Honored |
| Apple | Applebot-Extended | Control token only; does not crawl; disallow opts out of foundation-model training | Honored |
| Amazon | Amazonbot | Improves Amazon products; may train Amazon AI models | Honored (no crawl-delay) |
| Amazon | Amzn-SearchBot | Alexa and Amazon search; not used for training | Honored |
| Amazon | Amzn-User | User-initiated fetches | May not follow all directives |
| Meta | meta-externalagent | Training and product indexing | Honored |
| Meta | Meta-WebIndexer | Meta AI search quality and citations | Honored |
| Meta | meta-externalfetcher | User-requested link retrieval | May bypass robots.txt |
| Meta | facebookexternalhit | Link previews on Facebook, Instagram, Messenger | May bypass robots.txt |
| Common Crawl | CCBot | Open web archive widely used for model training | Honored |
| ByteDance | Bytespider | Crawler for ByteDance products (commonly cited for AI training) | Vendor says it honors the protocol; third-party reports of non-compliance, so enforce at CDN/WAF too |

Notes: a user-triggered fetcher is not blocked reliably by robots.txt; use
WAF or IP rules if that matters. Changes to robots.txt can take up to about 24
hours to apply at some vendors. Do not block by IP alone: the crawler then
cannot read robots.txt. Do not claim that blocking a training bot affects AI
search visibility; do claim that blocking a search bot can.

## 2. `llms.txt` (optional, low confidence)

A Markdown file at `/llms.txt` proposing a curated map of important pages for
LLMs (H1 site name, short blockquote summary, sections of links with one-line
descriptions; optional `/llms-full.txt`). It is a community proposal, not a
standard. Google's AI features documentation says Google Search does not use
llms.txt (or other special AI text files or markup) and that you do not need
them to appear in AI Overviews or AI Mode. Other services may use it. Treat as
a low-cost extra, never a priority fix, never a scoring penalty when absent,
and say so in the report.

## 3. Entity clarity

- Organization (and Person for authors) named consistently across pages.
- `Organization` schema: name, url, logo, `sameAs` to official profiles
  (LinkedIn, Wikipedia/Wikidata when they exist, social).
- About page explains who runs the site, history, location, credentials.
- Consistent NAP (name, address, phone) wherever shown.
- Brand mentions on third-party sites (reviews, press, directories) corroborate
  the entity; note it as an off-site item to check.

## 4. E-E-A-T evidence

| Signal | Check |
| --- | --- |
| Experience | First-hand detail: photos, case data, "we tested" |
| Expertise | Named authors with credentials and bio pages |
| Authoritativeness | Citations by others, awards, certifications, press |
| Trust | Contact details, policies, HTTPS, transparent ownership, corrections policy |

## 5. Citable content patterns

- Direct claim or answer in the first one to two sentences of a section.
- Specific facts: numbers, dates, named sources, definitions, comparisons;
  statistics with a cited origin.
- Self-contained passages: each section makes sense lifted out of context
  (engines retrieve passages, not pages).
- Descriptive headings that mirror real questions.
- Tables and lists for comparisons and steps.
- Original data, quotes from named experts, unique frameworks: what a generic
  summary cannot replicate.
- Outbound citations to authoritative sources.
- Visible "last updated" date and genuine updates.
- Consistency: one fact stated one way across the site.

## 6. Technical GEO

- Structured data matches visible content (see `schema-markup.md`).
- Clean canonical URLs so citations point to the right address.
- Sitemap with accurate lastmod; IndexNow (open protocol, supported by Bing and
  other participating engines; Google does not use it) for fast change
  notification where relevant.
- Multimedia with transcripts or captions; images with alt text.
- Main content not behind tabs that require interaction to load.

## 7. Measurement (name tools, do not guess)

- Referral traffic from AI engines in analytics (referrer domains of the engines).
- Manual prompt tests: ask the engines target questions and record whether the
  site is cited; repeat monthly.
- Third-party AI-visibility trackers where available.
- Search Console: Google counts AI Overviews and AI Mode links in Search
  performance data; Google's AI features documentation also describes a
  generative AI performance report. Check which reports exist for the
  property before promising them.

## Scoring hints

1-3: AI bots blocked or content only in JavaScript, no entity signals. 4-5:
reachable but vague, no authors, no facts. 6-7: clear entity, some citable
facts. 8-9: strong E-E-A-T, passage-level clarity, structured data. 10: model
source engines would quote.

Last verified: 2026-12-06

Sources:
- https://developers.openai.com/api/docs/bots
- https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler
- https://docs.perplexity.ai/guides/bots
- https://developers.google.com/crawling/docs/google-extended
- https://developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers
- https://developers.google.com/search/docs/appearance/ai-features
- https://support.apple.com/en-us/119829
- https://developer.amazon.com/amazonbot
- https://developers.facebook.com/docs/sharing/webmasters/web-crawlers/
- https://commoncrawl.org/ccbot
- https://www.indexnow.org/documentation
