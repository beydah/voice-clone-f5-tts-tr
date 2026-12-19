# Schema Markup (JSON-LD)

Reference for the "Structured Data" signals. Prefer JSON-LD in `<head>` or
`<body>`; Google recommends it. Markup must describe content that is visible on
the page; never mark up hidden or false data.

## Types by page

| Page | Types | Key properties |
| --- | --- | --- |
| Whole site (home) | `Organization` or `LocalBusiness`, `WebSite` | name, url, logo (min 112x112 px), `sameAs`, contactPoint; `WebSite` with `name` and `url`. Google has no required Organization properties. The sitelinks search box (SearchAction) was discontinued in 2024; `potentialAction` is optional and has no Google effect |
| About / team | `Organization`, `Person` | founder, employee, jobTitle, `sameAs` |
| Article / blog | `Article` or `BlogPosting`, `Person` author | Google lists no required properties; recommended: headline, author (name and url or `sameAs`), datePublished, dateModified, image |
| Product | `Product`, `Offer`, `AggregateRating`, `Review` | Required: name plus at least one of `review`, `aggregateRating`, `offers` (offers need `price`; `priceCurrency` required for merchant listings). Recommended: image, brand, sku, availability |
| Local business | `LocalBusiness` (specific subtype) | Required: name, address. Recommended: geo, telephone, url, openingHoursSpecification, priceRange |
| Service | `Service` | provider, areaServed, serviceType |
| FAQ | `FAQPage` | mainEntity: Question with acceptedAnswer (no Google rich result since 2026-05-07; optional, low priority) |
| How-to | `HowTo` | step list (optional; no Google rich result) |
| Navigation | `BreadcrumbList` | Required: itemListElement (at least two ListItems) with position, name, item (item optional on last) |
| Video | `VideoObject` | Required: name, thumbnailUrl, uploadDate. Recommended: description, contentUrl or embedUrl, duration |
| Event | `Event` | Required: name, startDate, location (Place with name and address). Recommended: offers, eventStatus |
| Course | `Course` | Course list rich result needs name and description on at least three courses plus an ItemList; provider recommended. The older Course info rich result was phased out in 2025 |
| Job | `JobPosting` | Required: title, description, datePosted, hiringOrganization, jobLocation (or applicantLocationRequirements for remote) |

Entity linking: give important nodes an `@id` (for example `https://example.com/#organization`)
and reference them from other nodes (`publisher: {"@id": ...}`) to build one
connected graph with `@graph`.

## Minimal examples

```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": "https://example.com/#organization",
      "name": "Example Co",
      "url": "https://example.com/",
      "logo": "https://example.com/logo.png",
      "sameAs": ["https://www.linkedin.com/company/example"]
    },
    {
      "@type": "Article",
      "headline": "How long does X take?",
      "datePublished": "2026-01-10",
      "dateModified": "2026-03-02",
      "author": {"@type": "Person", "name": "Jane Doe", "url": "https://example.com/team/jane"},
      "publisher": {"@id": "https://example.com/#organization"}
    }
  ]
}
```

## Rich result reality check (verify against current Google documentation)

- FAQ rich results: limited to well-known government and health sites in 2023;
  no longer shown in Google Search at all from 2026-05-07, with Search Console
  reporting and Rich Results Test support removed in 2026.
- HowTo rich results: no longer shown (2023).
- Removed or phased out 2024-2026: sitelinks search box (Nov 2024), Special
  Announcement, Course info, Claim Review, Estimated Salary, Learning Video,
  Vehicle Listing (2025), Practice problems (documentation removed Jan 2026).
  Google states these removals do not affect ranking; markup remains valid
  schema.org and may be used outside Google.
- Review snippets: need genuine, visible reviews; self-serving reviews of the
  organization on its own site are not eligible for some types.
- Still documented in Google's gallery (check the gallery for the current
  list): Article, BreadcrumbList, Organization, LocalBusiness, Product,
  Review snippet, VideoObject, JobPosting, Event, Course list, Recipe, Q&A
  (QAPage), Discussion forum, Profile page, Software app, Image metadata,
  Speakable (limited). Dataset is being narrowed to Dataset Search.
- Google says no special markup is needed for AI Overviews or AI Mode.
- Even where no rich result exists, valid markup helps machines understand
  entities, and non-Google engines use it.

## Audit checks

1. Presence: which types are on which pages (detect `application/ld+json`,
   `itemscope` microdata, RDFa).
2. Validity: parses as JSON, correct `@context`, required and recommended
   properties filled, correct types (dates ISO 8601, absolute URLs, numbers as
   numbers).
3. Match with visible content: price, rating, author, dates agree with the page.
4. No duplicates from several plugins emitting conflicting graphs.
5. Consistent entity: same name, logo, `sameAs` everywhere.
6. Coverage gaps: articles without author/dates, products without offers,
   missing BreadcrumbList on deep pages, local business without address.

## Validation tools (name them; you cannot run them via HTML fetch)

- Google Rich Results Test (eligibility for rich results).
- Schema Markup Validator at validator.schema.org (generic validity).
- Search Console Enhancements reports (live errors and coverage).

## Common errors

Trailing commas or smart quotes breaking JSON; relative URLs; wrong `@type`
casing; missing `dateModified`; price with currency symbol inside the number;
marking up content not on the page; multiple `Organization` nodes with
different names.

Last verified: 2026-12-06

Sources:
- https://developers.google.com/search/docs/appearance/structured-data/search-gallery
- https://developers.google.com/search/updates
- https://developers.google.com/search/blog/2025/06/simplifying-search-results
- https://developers.google.com/search/docs/appearance/structured-data/faqpage
- https://developers.google.com/search/docs/appearance/structured-data/article
- https://developers.google.com/search/docs/appearance/structured-data/product-snippet
- https://developers.google.com/search/docs/appearance/structured-data/organization
- https://developers.google.com/search/docs/appearance/structured-data/local-business
- https://developers.google.com/search/docs/appearance/structured-data/breadcrumb
- https://developers.google.com/search/docs/appearance/structured-data/video
- https://developers.google.com/search/docs/appearance/structured-data/event
- https://developers.google.com/search/docs/appearance/structured-data/job-posting
- https://developers.google.com/search/docs/appearance/structured-data/course
- https://developers.google.com/search/docs/appearance/ai-features
