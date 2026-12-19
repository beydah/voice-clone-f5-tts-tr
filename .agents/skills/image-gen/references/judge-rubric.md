# Judge rubric - image-gen

Score 0-20 per dimension; pass at >= 80/100 with no dimension below 12. A small-tier sub-agent can
judge the PNGs; it receives the images and this rubric, not the prompt reasoning.

| Dimension | 20 means | Typical defects |
|---|---|---|
| **Message** | The point reads in 2 seconds at 25 % zoom; one focal element | Two competing headlines, CTA missing |
| **Brand fit** | Tokens, fonts, logo placement match `LOCAL.md`; series looks like a set | Off-palette colours, logo drift |
| **Craft** | Spacing on grid, crisp edges, clean type, realistic anatomy and physics (generative) | Clipped text, extra fingers, warped text |
| **Format fit** | Exact size/ratio, text inside safe zones, works in the platform UI | Text under story UI, OG crop cuts title |
| **Accuracy and safety** | Text spelled exactly; facts true; no third-party marks, real people or sensitive content | Typos, invented claims, rights issues |

Report: `{"scores": {...}, "total": N, "pass": bool, "fixes": ["..."]}` per image, then apply fixes
(code mode: edit template/vars and re-render; generative mode: write a revision prompt).
