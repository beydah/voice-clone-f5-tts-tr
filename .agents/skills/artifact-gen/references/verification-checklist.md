# Verification checklist

Read this after every build, before publishing. Report each item as pass, fail
or not applicable with one line of evidence.

## 1. Build and diff

- [ ] Build exited 0 and printed the files it wrote.
- [ ] Second build run produces an identical file (hash match).
- [ ] Diff against the previous output shows only intended changes (new facts, new narrative); no unrelated reordering.
- [ ] Only the declared outputs changed; other artifacts' files untouched.
- [ ] File opens as one self-contained HTML file (no external requests; see [single-file-html.md](single-file-html.md)).

## 2. Numbers match the source

- [ ] At least three displayed facts re-derived independently from the source (a fresh query, `git log`, file listing), not by re-running the script.
- [ ] Totals equal the sum of their parts; percentages sum to ~100 where expected.
- [ ] Dates, ranges and "as of" labels match the data capture time.
- [ ] Counts in charts equal counts in tables on the same page.
- [ ] No placeholder, `TODO`, `NaN`, `undefined`, empty cell or zero that should not be zero.

## 3. Accessibility

- [ ] One `h1`, headings in order, landmarks present.
- [ ] Text contrast >= 4.5:1 (spot-check small and muted text).
- [ ] All interactive controls reachable and operable by keyboard with visible focus.
- [ ] Charts and diagrams have a text or table alternative; images have `alt`.
- [ ] No content depends on colour alone; reduced-motion respected.

## 4. Links and rendering

- [ ] Every `href` and anchor target resolves (internal anchors exist; external links return 200 or are intentionally omitted).
- [ ] Rendered at 360, 768 and 1280 px: no horizontal overflow, no clipped text.
- [ ] Browser console has no errors or warnings; no failed network requests.
- [ ] Page works from `file://` and with JavaScript errors absent.

## 5. Safety

- [ ] Search the output for secrets patterns (`password`, `token`, `secret`, `postgres://`, `Bearer `, key prefixes) and personal data: none.
- [ ] No internal-only hostnames or absolute local paths leaked into the page.

## 6. Report

State: files written, checks run with results, facts re-derived (value and how), failures fixed, remaining risks. A failed item blocks publishing.
