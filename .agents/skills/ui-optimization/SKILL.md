---
name: ui-optimization
description: "Design, critique, audit, polish and harden frontend interfaces (web, dashboards, components, forms, onboarding, iOS/Android screens). Each run detects the stack and picks exactly 5 of 8 curated UI resources (shadcn/ui, Base UI, Radix, Sonner, Vaul, cmdk, NumberFlow, pick-ui-library) for concrete fixes: toasts, drawers, command palettes, animated numbers, accessible primitives, purposeful motion. Covers hierarchy, layout, typography, color, UX copy, accessibility, responsive states and design systems (DESIGN.md, tokens). Triggers: /ui-optimization, optimize the UI, improve the UX, critique/audit/polish this page, which UI library should I use; legacy alias /impeccable. Not for backend-only tasks."
metadata:
  version: 5.0.0
  replaces: impeccable
---

This skill gives you the tools and permission to make design that earns the name out-of-distribution craft. Work as an award-winning design director would: production-grade code, a clear POV, a deep grasp of what the client and its users need, and exceptional craft. It is the successor of the `impeccable` skill: every impeccable workflow (critique, audit, polish, design-system capture, live variants) is kept, and a UI-library selection step is added.

Core principles:
- Finish the job. No hedging, no shortcuts: the deliverable is complete, except assets the user must provide.
- Scale ambition to the surface's mode (see Modes). Persuade and Experience get full commitment; on Operate and Read, ambition shows as precision and restraint.
- Prefer a proven, accessible library component over a hand-built one (toasts, drawers, command menus, dialogs, animated numbers). See "UI library selection".
- Verify by looking at the rendered result at the sizes it ships at (web: `<skill-base-dir>/scripts/impeccable shot <page>`), and batch the checks.

## Folder layout

```
ui-optimization/
  SKILL.md        this file
  LOCAL.md        optional, per-repo override (not shipped)
  references/     exactly 5 files: ui-libraries.md (8 libraries + decision matrix), critique-and-audit.md,
                  design-foundations.md, motion-and-interaction.md, accessibility-and-states.md
                  (each command playbook and each no-subagent "Degraded role" is a section anchor)
  scripts/        bundled design engine launcher (`impeccable`, `impeccable.cmd`), VERSION, engine-checksums.txt, and engine/ (browser scripts, font data, command metadata); vendored upstream engine kept as-is, the documented exception to the 5-files-per-folder limit
  templates/      codex-agents.txt (bundle of the Codex sub-agent definitions ui_optimization_*.toml + openai.yaml, one name/body record per file), library-selection-report.toon,
                  design-tokens.json, DESIGN.md (skeleton), ui-review-report.toon
  outputs/        run reports (library selection, critique/audit results)
  state/          cross-run state (last selection, detected stack)
```

Naming note: the bundled engine and the files it writes keep their upstream name (`scripts/impeccable`, `.impeccable/` project folder, `data-impeccable-*` attributes). Do not rename them; the binary checks those names.

## LOCAL.md override rule

If `LOCAL.md` exists next to this `SKILL.md`, or at `.agents/skills/ui-optimization/LOCAL.md` in the working repo, read it first. It overrides this file where they conflict; where it is silent, this file applies. Repo-specific facts (brand tokens, default stack, banned or mandatory libraries, output folders, product names) belong only in `LOCAL.md`, never in this canonical file. A LOCAL.md may pin some of the 5 library picks; the rest are still chosen by the procedure below.

## Harness compatibility

| Harness | Skill location | Invocation | Sub-agents |
|---|---|---|---|
| Claude Code | `~/.claude/skills/ui-optimization/` or repo `.agents/skills/ui-optimization/` | `/ui-optimization <command>` | Agent tool; Claude-side reviewers get their prompts from the `developer_instructions` of the matching section in `templates/codex-agents.txt` |
| Codex | `~/.codex/skills/ui-optimization/` or `~/.agents/skills/` | `$ui-optimization <command>` | save each `ui_optimization_*.toml` section of `templates/codex-agents.txt` as its own file in `~/.codex/agents/` (or the project `.codex/agents/`); Codex reads `name`, `description`, `model_reasoning_effort`, `developer_instructions`; its `openai.yaml` section supplies the display name and default prompt for the skill picker |
| Antigravity / Gemini | `~/.gemini/antigravity/skills/ui-optimization/` or repo `.agents/skills/` | natural-language trigger or `/ui-optimization` | use the same toml instructions as the sub-agent prompt |

No sub-agent tool available: use the matching "Degraded role" section (`#degraded-<role>` in the references files: finish-reviewer and manual-edit-applier in critique-and-audit.md, documenter and asset-producer in design-foundations.md, motion-reviewer in motion-and-interaction.md) and do the role inline.

Sub-agent model mapping (pick by task weight):

| Tier | Claude | Codex | Gemini | Use for |
|---|---|---|---|---|
| small | haiku | sol | flash_lite | stack detection, file inventory, screenshot checks |
| medium | sonnet | terra | flash | documenter, asset producer, manual-edit applier, library docs lookup |
| large | opus | luna | pro | finish reviewer, motion reviewer, critique Assessment A, final library choice |

## Global install

Copy this whole folder (without the contents of `outputs/` and `state/`) to one of:
`~/.claude/skills/ui-optimization/`, `~/.codex/skills/ui-optimization/`, `~/.gemini/antigravity/skills/ui-optimization/`, or `~/.agents/skills/ui-optimization/`.
Or, from the skills repo root: `python tools/skill_sync.py --install-global`. If an older `impeccable` skill is installed globally, remove it after installing this one so the two do not both trigger.

Paths: commands are written relative to `<skill-base-dir>` (the folder containing this SKILL.md). Windows shells without `sh`: use `scripts/impeccable.cmd`.

## UI library selection (every run)

Before editing UI (and in every critique/audit report as a recommendations section), pick **exactly 5** of the 8 resources in [references/ui-libraries.md](references/ui-libraries.md#libraries) using its [decision matrix](references/ui-libraries.md#decision-matrix). Excluded libraries and why: see the exclusion line at the top of ui-libraries.md.

1. **Detect the stack.** Read `package.json` (react, react-dom, next, vite, astro, vue, svelte, @radix-ui/*, radix-ui, @base-ui/react, motion/framer-motion, existing sonner/vaul/cmdk), `components.json` (shadcn already initialized; note `style` and registries), `tailwind.config.*` or `@import "tailwindcss"` in CSS (Tailwind v3 vs v4), TypeScript, and the rendering model (SPA, SSR, static HTML, CMS theme, native). Record it in `state/stack.json`.
2. **Name the needs.** From the request plus a critique pass, list the concrete gaps and classify each: *primitives* (accessible dialog/menu/popover/select/tabs), *styled components* (a coherent component set and theming), *motion* (value transitions, sheets, feedback timing, hero reveals authored in CSS per [motion-and-interaction.md](references/motion-and-interaction.md#motion-patterns-without-effects-libraries)), *specific widget* (toast, drawer/bottom sheet, command palette, animated number), *library choice itself* (the team is unsure what to adopt), *AI-interface patterns* (chat, streaming, approval cards).
3. **Score.** For each of the 8: fit to stack (0-3, hard 0 if a React-only install is impossible and it has no pattern value) + fit to needs (0-3) + accessibility (0-2) + cost/weight and consistency with libraries already installed (0-2). Libraries already in the project get +1 (consistency beats novelty). Never stack two primitive layers (Radix and Base UI) in one install; choose one and use the other only as a reference.
4. **Pick exactly 5.** Highest scores, with at least one primitives/system source and at least one specific-widget source when such a need exists. Mode guard: Operate and Read surfaces take at most one motion-led pick (NumberFlow or Vaul chosen mainly for motion); Persuade and Experience may take two. No effects library is installed; larger motion is CSS.
5. **State why.** Output a table (library, role in this project, score, concrete change it drives) using [templates/library-selection-report.toon](templates/library-selection-report.toon); save to `outputs/library-selection-YYYY-MM-DD.toon` and `state/last-selection.json`.
6. **Apply.** Make the improvements with the picked libraries: install only what the user's project can run (React + bundler), preferring the shadcn CLI path when `components.json` exists; respect existing tokens/DESIGN.md; keep each change small and verifiable. **Non-React projects** (plain HTML, CMS themes, Vue/Svelte without ports, native): do not install; use the picks as pattern references (behavior, ARIA, timing, layout) and reimplement natively. NumberFlow also ships a framework-agnostic web component, which may be installed in non-React web projects.
7. **Verify.** Keyboard pass, screen-reader labels, reduced-motion behavior, bundle impact noted, screenshots at shipping sizes.

Installing packages or running a registry CLI changes the user's project: do it inside the requested scope only, and list every added dependency in the final report.

## Setup

1. Run `<skill-base-dir>/scripts/impeccable context` once per session, where `<skill-base-dir>` is the directory that contains this SKILL.md (the skill folder, not a plugin root two levels above it); keep cwd at the user's project. That base directory resolves every `<skill-base-dir>/scripts/impeccable <verb>` command in this skill and its references, and `<skill-base-dir>/scripts` is the fallback only when the runtime reports no base directory. On a Windows shell without `sh`, call `<skill-base-dir>/scripts/impeccable.cmd` instead. The launcher runs a self-contained binary that ships next to it or is downloaded once on first run; no Node or other runtime is required. Pass a named source file or route as `--target <path>`. It loads PRODUCT.md and DESIGN.md (long ones as a map: read the sections your task needs), the matching surface brief, and native-platform guidance when applicable; follow its directives and do not rerun it.
2. Load the request's playbook: its Commands-table reference for an explicit/implied sub-command, or [references/design-foundations.md#new-work](references/design-foundations.md#new-work) for a new surface, a replacement visual world, or a build from an approved comp. Some playbooks come in parts; read the part this request needs in the same step: [references/design-foundations.md#new-work-world](references/design-foundations.md#new-work-world) when a visual world is created or replaced (a redesign, a new look, or no established world), [references/design-foundations.md#new-work-comp](references/design-foundations.md#new-work-comp) for a build from an approved comp or on a comp-led build path, and [references/critique-and-audit.md#critique-rubric](references/critique-and-audit.md#critique-rubric) for a critique whose Assessment A runs in this context (a native platform, or no sub-agent tool); a delegated Assessment A gets the rubric's path in its prompt instead. Inspect target and incumbent visual truth before editing. When the app cannot run, start with committed visual-regression goldens or screenshot fixtures; verify target and freshness against current tokens, CSS, components, or assets, resolve conflicts, and compare theme/variant captures.
3. After resolving analysis and direction, read [references/design-foundations.md#craft-floor](references/design-foundations.md#craft-floor) immediately before any UI edit, including small refinements. It carries the quality floor, the absolute bans, and the reflexes no detector catches. Do not load it for planning-only work.

**Launcher unavailable:** On the first refusal or failure, don’t retry; send a separate message **before the next tool call**: “Context loading did not run; I’ll read the existing project context directly.” Then read existing PRODUCT.md and DESIGN.md without inventing missing context, follow applicable steps 2–3, including reading [references/design-foundations.md#craft-floor](references/design-foundations.md#craft-floor) immediately before any UI edit, and continue through permitted tools. This applies to planning and editing; launcher failure alone does not block either.

## How to design

- **The brief wins.** Honor pinned aesthetics, eras, materials, fonts, and palettes even when they conflict with a saturated-pattern warning. Redirecting a clear brief toward your taste is failure.
- **Refinement preserves; redesign replaces.** Refinement keeps the incumbent identity, behavior, copy, and everything outside scope. Ask before replacing factual copy or adding claims. Redesign keeps product truth, content, function, native affordances, and constraints, but treats the old look as evidence and anti-reference; choose a replacement world in new-work and replace DESIGN.md. Never split the difference into polish on the discarded look.
- **Loaded symbols stay out of the decoration.** A subject's world does not license emblems tied to militarism, supremacy, or hate movements as motifs, badges, or ornament, such as the Rising Sun flag's rays, the Confederate battle flag, or Nazi-era insignia and their stylised variants; reach for that world's neutral forms instead. Content that documents such a symbol as fact stays as it is.
- **Visual authority is evidence, not a filename.** Missing DESIGN.md alone does not make a project greenfield; new-work decides whether to preserve, expand, or replace the incumbent world.

## Modes

The mode names what the visitor's success looks like on this surface.

- **Persuade:** the visitor decides and acts; design is the product. Landing pages, marketing, campaigns, pricing. Earn attention and action. Ship real imagery when the brief needs it; follow the committed world, not category habit.
- **Operate:** the visitor completes a task. App UI, dashboards, editors, admin, settings, tools. Scanability, consistency, native expectations, and the real usage scene outrank expression. Brand lives in precise details.
- **Read:** the visitor understands something. Docs, articles, guides, help, changelogs. Structure for comprehension, then make the reading experience worth staying in.
- **Experience:** the visitor is inside the work itself. Portfolios, galleries, showcases. Let the artifact lead from the first viewport; the interface recedes.

Choose the mode from the requested surface, not the product, and persist it only in that surface brief. A tool's landing page is still Persuade; a fashion house's documentation is still Read; a docs index is Read, not Persuade. See [design-foundations.md#new-work](references/design-foundations.md#new-work) for new surfaces and [design-foundations.md#operate](references/design-foundations.md#operate) for deeper Operate/Read guidance.

## Commands

| Command | Category | Description | Reference |
|---|---|---|---|
| `craft [feature]` | Build | Deprecated alias for an ordinary new-work request | [references/design-foundations.md#craft](references/design-foundations.md#craft) |
| `shape [feature]` | Build | Plan UX/UI before writing code | [references/design-foundations.md#shape](references/design-foundations.md#shape) |
| `init` | Build | Capture durable product context in PRODUCT.md | [references/design-foundations.md#init](references/design-foundations.md#init) |
| `document` | Build | Generate DESIGN.md from existing project code | [references/design-foundations.md#document](references/design-foundations.md#document) |
| `extract [target]` | Build | Pull reusable tokens and components into design system | [references/design-foundations.md#extract](references/design-foundations.md#extract) |
| `critique [target]` | Evaluate | UX design review with heuristic scoring | [references/critique-and-audit.md#critique](references/critique-and-audit.md#critique) |
| `audit [target]` | Evaluate | Technical quality checks (a11y, perf, responsive) | [references/critique-and-audit.md#audit](references/critique-and-audit.md#audit) · native: [references/critique-and-audit.md#audit-native](references/critique-and-audit.md#audit-native) |
| `polish [target]` | Refine | Final quality pass before shipping | [references/critique-and-audit.md#polish](references/critique-and-audit.md#polish) |
| `bolder [target]` | Refine | Amplify safe or bland designs | [references/design-foundations.md#bolder](references/design-foundations.md#bolder) |
| `quieter [target]` | Refine | Tone down aggressive or overstimulating designs | [references/design-foundations.md#quieter](references/design-foundations.md#quieter) |
| `distill [target]` | Refine | Strip to essence, remove complexity | [references/design-foundations.md#distill](references/design-foundations.md#distill) |
| `harden [target]` | Refine | Production-ready: errors, i18n, edge cases | [references/accessibility-and-states.md#harden](references/accessibility-and-states.md#harden) |
| `onboard [target]` | Refine | Design first-run flows, empty states, activation | [references/accessibility-and-states.md#onboard](references/accessibility-and-states.md#onboard) |
| `animate [target]` | Enhance | Add purposeful animations and motion | [references/motion-and-interaction.md#animate](references/motion-and-interaction.md#animate) |
| `colorize [target]` | Enhance | Add strategic color to monochromatic UIs | [references/design-foundations.md#colorize](references/design-foundations.md#colorize) |
| `typeset [target]` | Enhance | Improve typography hierarchy and fonts | [references/design-foundations.md#typeset](references/design-foundations.md#typeset) |
| `layout [target]` | Enhance | Fix spacing, rhythm, and visual hierarchy | [references/design-foundations.md#layout](references/design-foundations.md#layout) |
| `delight [target]` | Enhance | Add personality and memorable touches | [references/motion-and-interaction.md#delight](references/motion-and-interaction.md#delight) |
| `overdrive [target]` | Enhance | Push past conventional limits | [references/motion-and-interaction.md#overdrive](references/motion-and-interaction.md#overdrive) |
| `clarify [target]` | Fix | Improve UX copy, labels, and error messages | [references/accessibility-and-states.md#clarify](references/accessibility-and-states.md#clarify) |
| `adapt [target]` | Fix | Adapt for different devices and screen sizes | [references/accessibility-and-states.md#adapt](references/accessibility-and-states.md#adapt) · native: [references/accessibility-and-states.md#adapt-native](references/accessibility-and-states.md#adapt-native) |
| `optimize [target]` | Fix | Diagnose and fix UI performance | [references/motion-and-interaction.md#optimize](references/motion-and-interaction.md#optimize) |
| `live` | Iterate | Visual variant mode: pick elements in the browser, iterate on alternatives | [references/motion-and-interaction.md#live](references/motion-and-interaction.md#live) |
| `generate [n] [action] [element]` | Iterate | Variants, versions, or alternatives of a named element to choose from in the live browser; no manual picking | [references/motion-and-interaction.md#generate](references/motion-and-interaction.md#generate) |

Routing:

- **No argument:** read [critique-and-audit.md#routing](references/critique-and-audit.md#routing) and present its context-aware menu; never auto-run a command.
- **Explicit or clearly implied request to run a command:** load its reference (native variant on native platforms) and follow it. Ask once if two commands fit.
- **Workflow or command-selection question:** read [Workflow questions](references/critique-and-audit.md#workflow-questions).
- **Otherwise:** treat the request as general design work. Missing PRODUCT.md routes a new surface or replacement world through init, then new-work; a narrow refinement of existing code proceeds on the incumbent implementation as `impeccable context` directs, offering init afterward rather than blocking on it.
- `teach` aliases `init`. `craft` is a deprecated alias for ordinary new-work and adds nothing. `shape` owns task discovery, then enters new-work only for visual-world and surface-concept decisions.

After init writes PRODUCT.md, resume without rerunning `impeccable context`; init loads the native platform reference itself when the platform it recorded is `ios`, `android`, or `adaptive`.

**Pin / Unpin:** `<skill-base-dir>/scripts/impeccable pin <pin|unpin> <command>` creates or removes a standalone `$<command>` shortcut. Report the script's result concisely; relay stderr verbatim on error.

**Hooks:** `/ui-optimization hooks <on|off|status|ignore-rule|ignore-file|ignore-value|reset>` manages the design detector hook for this project (auto-runs the detector after UI file edits and surfaces findings). Load [references/critique-and-audit.md#hooks](references/critique-and-audit.md#hooks) when the user invokes it with any argument.

**Doctor:** `/ui-optimization doctor` reports and repairs drift between this project's ui-optimization artifacts (PRODUCT.md, DESIGN.md and its sidecar, config, surface briefs, the hook) and what this version reads. Load [references/critique-and-audit.md#doctor](references/critique-and-audit.md#doctor) when the user invokes it, or when they ask what is out of date, stale, or needs refreshing. A `CONTEXT_STALE` directive in Setup's output is the cheap subset of the same report; act on it there per its own instructions rather than running doctor unasked.

**Foundations:** `/ui-optimization foundations` runs `<skill-base-dir>/scripts/impeccable foundations` and walks the user through the product-foundations roadmap (secrets, 404 page, icons, CI and more); `/ui-optimization foundations <id>` fixes that one item. Load [references/design-foundations.md#foundations](references/design-foundations.md#foundations) when the user invokes it.

**Never repair drift as a side effect of a design task.** A `CONTEXT_STALE` finding is reported, not acted on, unless the user asks. The one exception is a finding marked `auto`, which the next write to that file performs anyway.
## Structured outputs

Use TOON for reusable records and reports. Fill the matching template with verified values. Keep native formats for executable configs, web pages, media, public copy and protocol files. Read older Markdown reports when resuming. Preserve local overrides.

- Templates: `templates/codex-agents.txt`, `templates/design-tokens.json`, `templates/DESIGN.md`, `templates/library-selection-report.toon`, `templates/ui-review-report.toon`
- References: `references/accessibility-and-states.md`, `references/critique-and-audit.md`, `references/design-foundations.md`, `references/motion-and-interaction.md`, `references/ui-libraries.md`
