# Site review workflow

## Set scope

Select a small representative page set: landing, key content/service, contact or checkout only if relevant. Record requested domain, page count, languages, viewports, duration and excluded interactions. Use a local supplied manifest for repeatability. Do not assume company domains or all four Self projects should be contacted. Network is off by default for helper scripts. For authorized public navigation use restrained requests; stop on 403/406/429, access challenges or host blocks, report evidence, and do not change identity to retry.

## Capture and inspect

- Capture the actual page at a wide viewport and a narrow viewport; include tablet or landscape when the design warrants it. Wait for stable rendering and note blocked resources.
- Check text clipping, overflow, overlaps, spacing, heading hierarchy, contrast, legibility, images, responsive navigation and focus visibility. Inspect the complete affected region before reporting.
- Check keyboard navigation, accessible names, labels, semantic structure and text alternatives. Automated signals are candidates; manual verification matters.
- Exercise only authorized reversible interactions. Links, menus, local filters and modal dismissal are generally appropriate; form submission, account changes, payments and destructive actions need explicit scope.
- Record console errors and failed requests, distinguishing app failures from extensions/environment or blocked third parties. A page load alone is not a full interaction test.
- Review visible spelling with language context and proper-name awareness. Do not auto-correct names or install/download dictionaries by default.
- Measure performance only with an available supported local/browser tool; record device, network conditions and method. Do not infer field metrics from one run.

## Findings

Each finding has a URL/local path, viewport, severity, reproducible trigger, observed result, expected user outcome, screenshot/log evidence, proposed fix and validation. Consolidate repeats. Use critical only for a blocked essential flow; distinguish cosmetic issues. Label untested paths and unknowns. Save reports locally in outputs/; publication and live fixes are separate user-authorized actions.
