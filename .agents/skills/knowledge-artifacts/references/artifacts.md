# Offline artifacts, diagrams and learning

Start with a useful content hierarchy and readable typography. Use native inline
SVG for diagrams, labelled nodes/connectors, a legend where relationships are not
obvious, and a text alternative. Pick flowchart for decisions, sequence for calls,
ER for data relationships, timeline for dates, swimlanes for ownership. Prefer
Mermaid when a compact engineering diagram already communicates the result.

Standalone HTML uses inline CSS/JS, semantic headings, labels and keyboard-reachable
controls. No CDN fonts, embedded private data or automatic external requests. Use
responsive layouts, reduced-motion preferences and print CSS. Keep editable source
alongside exports and independently inspect a rendered export before claiming fidelity.

Learning content states objectives and explains why answers are correct; distinguish
source evidence from invented examples. Label synthetic examples and validate them.
Use plausible distractors for quizzes and clear feedback; do not copy a private lesson
bank or preserve company names as default teaching content.

An artifact build verifies static structure, renders the actual output, checks its
primary interaction and then publishes only when requested. A static HTML audit does
not prove browser behavior, accessibility compliance or publication success.
