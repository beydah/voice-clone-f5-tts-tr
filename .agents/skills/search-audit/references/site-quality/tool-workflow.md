# Practical offline-to-browser workflow

All commands use the selected workspace as cwd, or explicit `--root PATH`.
Use `--json` or legacy `--format json`. No command installs dependencies.

1. Copy `config.example.json` to the ignored outputs/ and add the authorized site URL.
2. `python .agents/tools/site_page_select.py --config <config.json> --json` validates the scope without requests. Add `--network --out <selection.json>` only for the requested public inspection. Selection spreads menu, category and content pages rather than choosing only a homepage.
3. `python .agents/tools/site_visual_audit.py --urls-file <selection.json> --json` reports the plan. `--network --out-dir <new-evidence-directory>` captures desktop/mobile screenshots, console/HTTP/overflow/image and performance evidence if Playwright and its browser already exist. No form/filter interaction is performed. Blocks stop the scan. Browser availability is a limit, never a pass.
4. `python .agents/tools/site_spell_check.py --text <text.txt> --json` identifies encoding damage, repeated words and placeholder text offline. `--audit <audit.jsonl>` uses explicit text_file references under root. `--dictionary --lang tr` adds licensed Hunspell lookup if spylls is already installed; skipped dictionary work is reported.
5. `python .agents/tools/site_findings_merge.py --dir <evidence-directory> --json` merges audit JSONL, selection, spell and optional design-*.json into priorities/actions. Add `--out <new-findings.json>` to save. No fixed model is required for design notes.
6. `python .agents/tools/site_checkup_report.py --findings <findings.json> --out <new-report.html> --json` writes a portable keyboard/touch-friendly report. This adapter renders text evidence; screenshots stay in the explicit evidence folder.

Offline source checks: `page_head_check.py --html <page.html> --url https://example.invalid/guide --json` diagnoses H1/title/canonical/JSON-LD. `site_keyword_crawl.py --html <page.html> --json` extracts metadata/headings/FAQ and counts. A public crawl requires `--site <URL> --network --limit 25` and is read-only.

Do not treat a heuristic score as a validated UX observation. Record inspected URL, viewport, evidence path, impact, action and verification. All local outputs must remain under the selected root, cannot overwrite an existing file, and cannot target private areas. No email, commit, publishing or site edits are performed.
