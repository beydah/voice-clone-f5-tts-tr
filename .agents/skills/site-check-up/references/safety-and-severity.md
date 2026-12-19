# Safety rules and severity scale

## Live-server safety (non-negotiable)

- One request at a time; at least `delay_s` (default 3 s, minimum 1.5 s) between pages.
- Browser-like User-Agent, no cookies, no cache-busting query strings, no retries.
- A 403 / 406 / 429, a WAF or CAPTCHA page, or 3 timeouts in a row stop the **whole** run
  (`status: blocked`). Report it; do not change UA, rotate IPs, probe the firewall or retry.
- Never fill forms, log in, add to cart, pay or solve CAPTCHAs. Browser verification only opens
  pages and reads them.
- Trackers/analytics requests are blocked in the browser audit so the run does not pollute stats.

## Severity

| Severity | Meaning | Examples |
|---|---|---|
| critical | page unusable or wrong for every visitor | 4xx/5xx, soft 404, empty page, unstyled page |
| high | clearly broken for many visitors | horizontal scroll, broken images, LCP > 4 s, CLS > 0.25 |
| medium | noticeable quality problem | console/JS errors, missing JS/font, LCP 2.5-4 s, TTFB > 1.8 s, page > 5 MB, spelling error |
| low | polish | minor visual notes |

## Budgets

LCP <= 2.5 s, CLS <= 0.1, TTFB <= 1.8 s, transferred weight <= 5 MB (p75 per site in the report).

## Evidence

Every finding lists the affected pages and, where available, a screenshot path relative to the
run folder. Spelling counts as a finding only after a reviewer marked it `error`.
