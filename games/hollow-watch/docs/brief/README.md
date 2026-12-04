# Hollow Watch: Hermes pack (v2, clean)

## How to use
1. Paste **01-MASTER-PROMPT.md** as the prompt. It is the single source of truth.
2. Attach the `layout/` and `concept-art/` folders. Nothing else.

## Priority when sources disagree
1. 01-MASTER-PROMPT.md
2. layout/hollow-watch-layout.json
3. layout/*.png and *.svg
4. concept-art/

## Contents
| Path | Role | Rule |
|---|---|---|
| 01-MASTER-PROMPT.md | Game, math, features, 3D presentation, animation spec | Wins over everything |
| layout/hollow-watch-layout.json | Normalized screen positions for hero, 15 openings, HUD, banner, safe area (16:9 and 9:16) | Authority for framing and on-screen proportions |
| layout/*.png, *.svg | Neutral wireframes of the same layout | Diagrams only. Never use their colors, lines or labels as art, and never feed them to Meshy or image generators |
| concept-art/ | Mood references: street plates, hero, symbols, bosses | Mood, silhouette, palette, lighting intent only. No tracing, no framing. Ignore cutout halos and wall fragments |

## Meshy input hygiene
Single subject, plain neutral background, full body, no wall or window pieces, no text. The boss images include wall fragments: make a clean isolated derivative before Meshy.

## Known gaps
- No concepts yet for M1, M2, M3 and the low pays L1 to L4. Hermes builds turnarounds from the text and asks for approval.
- All `{{PLACEHOLDERS}}` in the master prompt still need engine and business values.
