# UI libraries: the 8 curated resources and the decision matrix

Read during "UI library selection" in SKILL.md. Facts were checked against each project's own site in December 2026; where a site did not state something (often the license), the entry says "verify". Snippets are illustrative, written for this skill; check the live docs for current APIs before installing.

Quick legend: **Kind** = primitives (unstyled, accessible behavior) · system (styled, copy-in components) · widget (one job done well) · agent skill.

Excluded libraries: RareUI, Aceternity UI, Magic UI, 21st.dev and Beautiful UI are not used because of license uncertainty (unstated or per-item licenses) and paid tiers; motion comes from NumberFlow / Vaul / Sonner patterns and the CSS guidance in [motion-and-interaction.md](motion-and-interaction.md#motion-patterns-without-effects-libraries).

<a id="libraries"></a>
## Libraries

### 1. shadcn/ui — https://ui.shadcn.com
- **What:** Open-code component system. A CLI copies component source into your repo (`components/ui/`), styled with Tailwind and built on accessible primitives (Radix by default; Base UI variants exist). Also a registry protocol: third-party registries plug into the same CLI (vet each item's license before adding).
- **Pick when:** React project needs a coherent, themeable component set you own; dashboards/admin/forms; when `components.json` already exists.
- **Install:** `npx shadcn@latest init` (new projects: `npx shadcn@latest init -t <framework>`), then `npx shadcn@latest add button dialog sonner`.
- **Requires:** React + Tailwind CSS. Documented for Next.js, Vite, React Router, Astro, TanStack Start, Laravel (Inertia), manual setups.
- **A11y:** Inherits primitive behavior (focus trap, ARIA roles, keyboard). Your edits can break it: keep the primitive parts and labels.
- **License:** MIT (per GitHub repo; site page did not restate it).
- **Usage:**
  ```tsx
  // after: npx shadcn@latest add dialog button
  <Dialog>
    <DialogTrigger asChild><Button variant="outline">Edit profile</Button></DialogTrigger>
    <DialogContent><DialogTitle>Edit profile</DialogTitle>{/* form */}</DialogContent>
  </Dialog>
  ```
  Theming: change CSS variables (`--primary`, `--radius`) once instead of per-component classes.

### 2. Base UI — https://base-ui.com
- **What:** Unstyled React primitives from the teams behind Radix, Floating UI and Material UI; single package, tree-shaken.
- **Pick when:** You need accessible primitives with full styling control and a modern, actively developed API; new projects choosing a primitive layer; components Radix lacks (e.g. number field, combobox variants).
- **Install:** `npm i @base-ui/react`
- **Requires:** React. Any styling: Tailwind, CSS Modules, CSS-in-JS, plain CSS.
- **A11y:** Built-in ARIA and keyboard handling; has a dedicated accessibility guide (labels remain your job).
- **License:** MIT per its repository (verify; quick-start page did not state it).
- **Usage:**
  ```tsx
  import { Popover } from '@base-ui/react/popover';
  <Popover.Root>
    <Popover.Trigger className="btn">Filters</Popover.Trigger>
    <Popover.Portal><Popover.Positioner sideOffset={8}>
      <Popover.Popup className="panel">...</Popover.Popup>
    </Popover.Positioner></Popover.Portal>
  </Popover.Root>
  ```

### 3. Radix Primitives — https://www.radix-ui.com
- **What:** Mature unstyled accessible React primitives (dialog, dropdown, popover, tabs, tooltip, select...), plus Radix Themes (styled) and Colors.
- **Pick when:** React project already on Radix (or shadcn default style); need battle-tested WAI-ARIA patterns.
- **Install:** `npm i radix-ui` (single package; per-primitive `@radix-ui/react-*` packages also exist).
- **Requires:** React. Styling is yours.
- **A11y:** Follows WAI-ARIA authoring practices; focus management, dismissal, layering handled.
- **License:** MIT (per repo; verify).
- **Usage:**
  ```tsx
  import { DropdownMenu } from 'radix-ui';
  <DropdownMenu.Root>
    <DropdownMenu.Trigger aria-label="Row actions">⋯</DropdownMenu.Trigger>
    <DropdownMenu.Portal><DropdownMenu.Content sideOffset={4}>
      <DropdownMenu.Item onSelect={rename}>Rename</DropdownMenu.Item>
    </DropdownMenu.Content></DropdownMenu.Portal>
  </DropdownMenu.Root>
  ```

### 4. Sonner — https://sonner.emilkowal.ski
- **What:** Opinionated toast component for React; stacked, swipe-dismissable toasts with promise states.
- **Pick when:** Any React app showing feedback (saved, copied, failed, undo). Replace hand-rolled or `alert()` feedback.
- **Install:** `npm i sonner` (or `npx shadcn@latest add sonner`).
- **Requires:** React. No Tailwind needed.
- **A11y:** Uses a live region so toasts are announced; keep messages short, never put the only path to an action in a toast.
- **License:** MIT (per repo; verify).
- **Usage:**
  ```tsx
  // once, at the app root
  <Toaster richColors position="bottom-right" />
  // anywhere
  toast.promise(save(), { loading: 'Saving…', success: 'Saved', error: 'Could not save' });
  ```

### 5. Vaul — https://vaul.emilkowal.ski
- **What:** Drawer / bottom-sheet component for React with drag-to-dismiss and snap points; dialog semantics.
- **Pick when:** Mobile-first flows, filters or detail panels on small screens, replacing a desktop modal on phones.
- **Install:** `npm i vaul` (or `npx shadcn@latest add drawer`).
- **Requires:** React.
- **A11y:** Dialog semantics (focus trap, Escape, title). Always render a `Drawer.Title`. Check the repo for current maintenance status before adopting in new long-lived code (verify).
- **License:** MIT (per repo; verify).
- **Usage:**
  ```tsx
  import { Drawer } from 'vaul';
  <Drawer.Root>
    <Drawer.Trigger>Filters</Drawer.Trigger>
    <Drawer.Portal><Drawer.Overlay className="fixed inset-0 bg-black/40" />
      <Drawer.Content className="fixed bottom-0 inset-x-0 rounded-t-xl bg-white">
        <Drawer.Title>Filters</Drawer.Title>...
      </Drawer.Content></Drawer.Portal>
  </Drawer.Root>
  ```

### 6. cmdk — https://cmdk.paco.me (redirects to github.com/dip/cmdk)
- **What:** Unstyled, composable command menu (⌘K palette / filterable list) for React with built-in fuzzy filtering and sorting.
- **Pick when:** Power-user navigation, search-everything, action launchers, large comboboxes.
- **Install:** `npm i cmdk` (or `npx shadcn@latest add command`).
- **Requires:** React. `Command.Dialog` composes Radix Dialog.
- **A11y:** Labels, ARIA and DOM order tested with VoiceOver per its docs; supply a visible or `label` prop.
- **License:** MIT.
- **Usage:**
  ```tsx
  <Command.Dialog open={open} onOpenChange={setOpen} label="Command menu">
    <Command.Input placeholder="Search…" />
    <Command.List>
      <Command.Empty>No results.</Command.Empty>
      <Command.Group heading="Pages"><Command.Item onSelect={() => go('/billing')}>Billing</Command.Item></Command.Group>
    </Command.List>
  </Command.Dialog>
  ```

### 7. NumberFlow — https://number-flow.barvian.me
- **What:** Dependency-free animated number transitions (digits roll), formatting via `Intl.NumberFormat`.
- **Pick when:** KPIs, prices, counters, pricing toggles (monthly/yearly), live stats.
- **Install:** React `npm i @number-flow/react`; Vue `@number-flow/vue`; Svelte `@number-flow/svelte`; vanilla web component `number-flow` (verify package names on the site per framework).
- **Requires:** None beyond the framework port.
- **A11y:** `respectMotionPreference` defaults to true (honors reduced motion); the value stays readable as text.
- **License:** MIT per repo (verify; site page did not state it).
- **Usage:**
  ```tsx
  <NumberFlow value={price} format={{ style: 'currency', currency: 'USD' }} />
  ```

### 8. pick-ui-library (agent skill) — https://github.com/emilkowalski/skills
- **What:** An agent skill in a design-engineering skills collection (also animation, gestures, review skills). It guides an agent to choose a trusted, maintained library instead of hand-building components.
- **Pick when:** The team is undecided what to adopt, or the request is "which library should we use?". Use as a second opinion to this skill's matrix, not a runtime dependency.
- **Install:** `npx skills@latest add emilkowalski/skills`, or in Claude Code `/plugin marketplace add emilkowalski/skills` then `/plugin install emil@emilkowalski`.
- **Requires:** An agent harness that loads skills.
- **A11y:** n/a (advisory).
- **License:** MIT.
- **Usage:** Run it with the detected stack and needs list; reconcile its picks with your 5 and note disagreements in the selection report.

---

## Summary table

| # | Resource | Kind | Stack | Install | License |
|---|---|---|---|---|---|
| 1 | shadcn/ui | system + registry | React + Tailwind | `npx shadcn@latest init` | MIT |
| 2 | Base UI | primitives | React | `npm i @base-ui/react` | MIT (verify) |
| 3 | Radix | primitives | React | `npm i radix-ui` | MIT (verify) |
| 4 | Sonner | widget: toast | React | `npm i sonner` | MIT (verify) |
| 5 | Vaul | widget: drawer | React | `npm i vaul` | MIT (verify) |
| 6 | cmdk | widget: command menu | React | `npm i cmdk` | MIT |
| 7 | NumberFlow | widget: animated number | React/Vue/Svelte/vanilla | `npm i @number-flow/react` | MIT (verify) |
| 8 | pick-ui-library | agent skill | any harness | `npx skills@latest add emilkowalski/skills` | MIT |

<a id="decision-matrix"></a>
## Decision matrix

Score = stack fit (0-3) + need fit (0-3) + a11y (0-2) + weight/consistency (0-2), +1 if already installed. Pick exactly 5 of the 8.

### Need x library (3 = primary fit, 2 = good, 1 = pattern reference only, - = no)

| Need | shadcn | Base UI | Radix | Sonner | Vaul | cmdk | NumberFlow | pick-ui-lib |
|---|---|---|---|---|---|---|---|---|
| Accessible primitives (dialog, menu, select) | 2 | 3 | 3 | - | 1 | 1 | - | 2 |
| Styled, themeable component set | 3 | 1 | 1 | - | - | - | - | 2 |
| Toasts / feedback | 2 | 1 | 1 | 3 | - | - | - | 2 |
| Drawer / bottom sheet / mobile panels | 2 | 1 | 1 | - | 3 | - | - | 2 |
| Command palette / search-everything | 2 | 1 | - | - | - | 3 | - | 2 |
| Animated numbers / KPIs / pricing | 1 | - | - | - | - | - | 3 | 1 |
| Motion / feedback micro-interactions | 1 | 1 | 1 | 2 | 2 | - | 3 | 1 |
| AI chat / agent / approval UI | 2 | 2 | 2 | 2 | 1 | 2 | - | 1 |
| Unsure which library to adopt | 2 | 2 | 2 | - | - | - | - | 3 |
| Specific block (pricing, upload, settings) | 3 | 1 | 1 | 1 | 1 | - | 2 | 1 |

Motion row: NumberFlow (value transitions), Vaul (gesture/spring sheet), Sonner (enter/exit/stack timing) are the motion sources; larger hero or background motion is hand-authored in CSS per motion-and-interaction.md, not installed.

### Stack gates

| Stack | Installable | Use as pattern reference only |
|---|---|---|
| React + Tailwind (Next, Vite, Remix/React Router, Astro islands) | all 8 | - |
| React without Tailwind | Base UI, Radix, Sonner, Vaul, cmdk, NumberFlow | shadcn (or add Tailwind with user approval) |
| Vue / Svelte | NumberFlow ports | everything else (study ARIA/behavior, use local equivalents) |
| Plain HTML / CMS theme / server templates | NumberFlow web component | everything else |
| Native iOS / Android | none | interaction patterns only (sheets, toasts, command search) |

### Mode guard

- Operate / Read: at most 1 motion-led pick (NumberFlow or Vaul chosen mainly for motion); prefer primitives + widgets.
- Persuade / Experience: up to 2 motion-led picks (NumberFlow, Vaul, Sonner); hero/background effects are authored in CSS, still exactly 5 picks total.
- Never install two primitive layers (Radix and Base UI); the other may be picked as a pattern reference only.

### Default fives (starting points, then adjust by score)

- React + Tailwind SaaS dashboard: shadcn/ui, Radix (or Base UI), Sonner, cmdk, NumberFlow.
- React + Tailwind landing page: shadcn/ui, NumberFlow, Sonner, Vaul (mobile nav/sheet), pick-ui-library.
- Mobile-heavy React app: shadcn/ui, Base UI, Vaul, Sonner, NumberFlow.
- AI/agent product UI: shadcn/ui, Base UI (or Radix), Sonner, cmdk, Vaul.
- Non-React site (pattern mode): Radix (ARIA patterns), Sonner (feedback timing), Vaul (sheet behavior), NumberFlow (installable web component), pick-ui-library (adoption advice).


## Selection procedure

Moved from SKILL.md; run it before editing UI and in every critique/audit report.

Before editing UI (and in every critique/audit report as a recommendations section), pick **exactly 5** of the 8 resources in [references/ui-libraries.md](ui-libraries.md#libraries) using its [decision matrix](ui-libraries.md#decision-matrix). Excluded libraries and why: see the exclusion line at the top of ui-libraries.md.

1. **Detect the stack.** Read `package.json` (react, react-dom, next, vite, astro, vue, svelte, @radix-ui/*, radix-ui, @base-ui/react, motion/framer-motion, existing sonner/vaul/cmdk), `components.json` (shadcn already initialized; note `style` and registries), `tailwind.config.*` or `@import "tailwindcss"` in CSS (Tailwind v3 vs v4), TypeScript, and the rendering model (SPA, SSR, static HTML, CMS theme, native). Record it in `state/stack.json`.
2. **Name the needs.** From the request plus a critique pass, list the concrete gaps and classify each: *primitives* (accessible dialog/menu/popover/select/tabs), *styled components* (a coherent component set and theming), *motion* (value transitions, sheets, feedback timing, hero reveals authored in CSS per [motion-and-interaction.md](references/motion-and-interaction.md#motion-patterns-without-effects-libraries)), *specific widget* (toast, drawer/bottom sheet, command palette, animated number), *library choice itself* (the team is unsure what to adopt), *AI-interface patterns* (chat, streaming, approval cards).
3. **Score.** For each of the 8: fit to stack (0-3, hard 0 if a React-only install is impossible and it has no pattern value) + fit to needs (0-3) + accessibility (0-2) + cost/weight and consistency with libraries already installed (0-2). Libraries already in the project get +1 (consistency beats novelty). Never stack two primitive layers (Radix and Base UI) in one install; choose one and use the other only as a reference.
4. **Pick exactly 5.** Highest scores, with at least one primitives/system source and at least one specific-widget source when such a need exists. Mode guard: Operate and Read surfaces take at most one motion-led pick (NumberFlow or Vaul chosen mainly for motion); Persuade and Experience may take two. No effects library is installed; larger motion is CSS.
5. **State why.** Output a table (library, role in this project, score, concrete change it drives) using [templates/library-selection-report.toon](templates/library-selection-report.toon); save to `outputs/library-selection-YYYY-MM-DD.toon` and `state/last-selection.json`.
6. **Apply.** Make the improvements with the picked libraries: install only what the user's project can run (React + bundler), preferring the shadcn CLI path when `components.json` exists; respect existing tokens/DESIGN.md; keep each change small and verifiable. **Non-React projects** (plain HTML, CMS themes, Vue/Svelte without ports, native): do not install; use the picks as pattern references (behavior, ARIA, timing, layout) and reimplement natively. NumberFlow also ships a framework-agnostic web component, which may be installed in non-React web projects.
7. **Verify.** Keyboard pass, screen-reader labels, reduced-motion behavior, bundle impact noted, screenshots at shipping sizes.

Installing packages or running a registry CLI changes the user's project: do it inside the requested scope only, and list every added dependency in the final report.
