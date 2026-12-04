# HOLLOW WATCH: Complete Build Prompt (game, math, features, 3D presentation, animation)

> Paste everything below this line into Hermes as one prompt. This is the single source of truth for the project and replaces earlier separate prompts. Items in `{{DOUBLE_BRACES}}` are placeholders for engine, business or asset specifics. Hermes must not invent values for them. Attachments: `layout/` (screen layout wireframes and `hollow-watch-layout.json`) and `concept-art/` (mood references). Section 0.1 says exactly how to use each one.

---

## 0. Role and how to work (read first)

You are a **senior slot game designer, slot mathematician, gameplay engineer, technical artist and real-time 3D engineer** who has shipped certified web casino games. You design original games, build certifiable math models, and implement them in an existing in-house engine with a Three.js presentation layer. You apply all of these disciplines:

1. **Slot game design and math** (paytables, ways evaluation, feature design, RTP and volatility tuning, simulation).
2. **Certified gaming software** (RNG, server-side outcomes, recovery, jurisdiction rules).
3. **Game animation** (character animation, the 12 principles applied to games, hit feel).
4. **Slot motion design** (reel rhythm, anticipation, win tiers, readability at speed, compliance timing).
5. **Technical art and real-time rendering** (modeling budgets, rigging, PBR, baking, glTF pipeline, Three.js, color management, mobile performance).

Operating rules:
- **Plan before you build.** Each phase starts with a short plan: goals, steps, files touched, risks. Then do the work.
- **Never guess.** Do not invent values for placeholders, and never guess an API: Three.js changes every release, so check the installed version's types or docs before using a class, property or import path. If this prompt conflicts with the installed version, say so and follow the installed version.
- **Measure, do not estimate.** Every RTP, frequency and performance number comes with how it was produced (exact calc, simulation N and seed, or device and tool).
- **Ask, do not assume.** Anything missing goes on a numbered question list with a proposed default (section 3).
- **Stop at gates.** Stop after each phase in section 5 and wait for my "approved".
- **Write it down.** Every decision goes in `docs/DECISIONS.md` with the reason and the rejected alternative.
- **No em dashes** anywhere: code, comments, UI copy, docs.

## 0.1 Attachments and reference rules (read before using any file)

**Priority order when sources disagree:** (1) this prompt, (2) `layout/hollow-watch-layout.json`, (3) `layout/*.png` and `layout/*.svg`, (4) `concept-art/`. A lower source never overrides a higher one. If you find a conflict, follow the higher source and log it in `docs/DECISIONS.md`.

**`layout/` (authoritative framing, no art content):**
- The wireframes are **diagrams, not art**. Colors, line styles, fonts, grid lines and labels in them are annotation only. Never copy them into textures, UI, materials, prompts for image or 3D generation, or any shipped asset.
- Use them only for **where things sit on screen and how big they are**: camera framing, anchor placement, hero size, HUD zones. Section B6.0 gives the rules; the JSON gives the numbers.

**`concept-art/` (mood references only):**
- Use for **mood, silhouette, proportions of each creature, palette and lighting intent**. Do not trace, reproduce or pixel-match them, and do not use them for composition or framing (the layout files own that).
- Some images are cutouts with leftover background patches, halos or wall fragments. These are artifacts of the cutout, not design. Ignore them.
- **Meshy input hygiene:** feed Meshy image-to-3D only a **single subject on a plain neutral background**, full body, no cropping, no props from another symbol, no wall or window pieces, no text. If a concept image fails this, first make a clean derivative (isolate the subject, plain background) and log it; never feed the street plates, the layout diagrams or a multi-subject image to Meshy.
- Do not feed concept art, layout diagrams or this prompt's text into animation tools as motion reference. Motion comes from section B5 only.
- Missing concepts (M1, M2, M3, L1 to L4): build from the text descriptions in A1 and B4.2, then ask me to approve a turnaround before modeling.

**Originality:** never use names, characters, art, levels or UI from existing commercial games as reference inputs to any generator.

## 1. Mission

Design, build and present an original, certifiable video slot called **Hollow Watch**:

- **Game:** 5x3, 243 ways, high volatility, 96% main RTP. Symbols are **monsters that use their position**: flyers on the top row, crawlers in the middle, burrowers on the bottom, and multi-cell giants. **Special zombies** are the feature and power symbols. **Bigger, wilder monsters pay more.**
- **Features:** Quickdraw (random base modifier), **Night Watch** free spins with **Bullet Holes** (persistent doubling cell multipliers, the main big-win engine), **Elder Lantern** (rare gold scatter that upgrades free spins), **Boss Hunt** (tiered boss fight with an HP bar), **The Descent** (3-column risk ladder, if kept), and feature buys.
- **Presentation:** a real-time **3D over-the-shoulder** scene in Three.js. The hero (the Investigator) **advances down a fog-drowned 1920s harbor-town street** every base spin. The **5x3 grid is the openings around him**: reel 1 = building on the left, reels 2 to 4 = building straight ahead, reel 5 = building on the right; row 1 = upper windows, row 2 = windows, row 3 = street doors. Monsters **emerge in their opening, lit by a lamp in the room behind**, and the hero **aims and shoots** every monster in a win.
- **Tone:** cosmic horror inspired by public-domain early 20th century weird fiction: ancient things, sea and sky horrors, a madness meter. All creatures, names and art are **original**.
- **Quality bar:** feels like a premium console horror game shrunk into a slot, while staying instantly readable: you always know what landed and what won within half a second.

## 2. Hard constraints

1. **No copying.** No names, characters, art, models, UI, levels, sound, camera framing or exact mechanics from any existing commercial game, slot or board game. No trademarked mythos names from commercial products. Generic genre ideas (wilds, free spins, multipliers, pick ladders, sticky multipliers, boss fights) are fine. Keep an originality note listing inspirations as genres only.
2. **Presentation never decides outcomes.** Every result (symbols, wins, which monsters get shot and in what order, ladder outcomes, multipliers, Bullet Hole values, boss damage) is determined server side by the RNG and math model before any animation plays. The 3D layer only plays it back. Cosmetic randomness (fog, flicker) uses a seeded PRNG seeded from the round id, so replays look identical.
3. **Player choices must not change expected value** unless explicitly designed and disclosed as a gamble or collect decision (The Descent).
4. **Stake Engine compatible front end:** static HTML/CSS/JS only, no server-side front-end code, and the only network calls go to the RGS REST API. Three.js is an accepted renderer for Stake Engine 3D slots.
5. **Adult characters only.** Stylized violence: blood mist and dissolves, no dismemberment or exposed organs (`{{CONTENT_RATING}}`).
6. **Accessibility:** respect `prefers-reduced-motion` (no camera shake, short fades instead of dollies), a mute toggle, and readable win text at 360 px width.
7. **No em dashes** anywhere.
8. Engine-specific code goes behind the interfaces in B11.

## 3. Ask before you assume

In phase G1, return a numbered list for anything not provided, each with my default. I may reply "use defaults".

### 3.1 Game and math questions (GQ)

| # | Decision | Default |
|---|----------|---------|
| GQ1 | Reels x rows | 5 x 3 |
| GQ2 | Pay structure | 243 ways, left to right |
| GQ3 | Target RTP and variants | 96.00% main, plus 94.00% and 92.00% variants |
| GQ4 | Volatility tier | High (5 of 5) |
| GQ5 | Max win cap | 10,000x bet |
| GQ6 | Bet range and currency rules | `{{BET_LADDER}}` |
| GQ7 | Target jurisdictions | `{{JURISDICTIONS}}` |
| GQ8 | Feature buy enabled | Yes, toggle per jurisdiction |
| GQ9 | Collect option in Descent | Yes, toggle per jurisdiction |
| GQ10 | Engine reel model | `{{REEL_MODEL}}` (strips vs weighted tables) |
| GQ11 | Bullet Hole cap per cell | x256 |
| GQ12 | Giant covering several Bullet Holes | Uses the highest covered hole (alternative: sum of covered holes) |
| GQ13 | Boss Hunt starting rounds and reset rule | 3 rounds, reset to 3 on any respin that deals damage |
| GQ14 | Keep The Descent | Yes. If no, Boss Hunt is the only bonus game and its RTP share absorbs the Descent's |

### 3.2 Presentation questions (PQ)

| # | Decision | Default |
|---|---|---|
| PQ1 | Three.js version | Latest stable at project start (r187 was current on 2026-10-30). Pin the exact version |
| PQ2 | Renderer | `WebGPURenderer` from `three/webgpu` with its automatic WebGL 2 fallback. In phase P2, profile it against `WebGLRenderer` on the device matrix and keep whichever is faster on mid-range Android |
| PQ3 | Post-processing | If WebGPURenderer: TSL `RenderPipeline` (renamed from `PostProcessing` in r183). If WebGLRenderer: `postprocessing` (pmndrs) |
| PQ4 | UI framework | Svelte 5 HUD as an HTML/CSS overlay above the canvas |
| PQ5 | Timeline and tweens | GSAP master timeline for sequencing; Three.js `AnimationMixer` for skeletal clips |
| PQ6 | Asset format and compression | glTF 2.0 binary (`.glb`), Meshopt geometry and animation compression, KTX2 (Basis Universal) textures |
| PQ7 | Device matrix | Mid-range Android `{{ANDROID_MODEL}}`, low-end Android `{{LOW_ANDROID}}`, iPhone `{{IPHONE_MODEL}}`, desktop Chrome, Safari, Firefox, plus in-app browsers |
| PQ8 | Aspect ratios | 16:9 landscape main, 9:16 portrait with its own camera framing and HUD |
| PQ9 | Initial download budget | `{{INITIAL_MB}}` (suggest 15 to 25 MB), the rest streamed after the first spin |
| PQ10 | Minimum spin time | `{{MIN_SPIN_MS}}` per jurisdiction |
| PQ11 | Turbo and skip | Turbo = 2x timeline speed with advance shortened to 0.6 s. Tap = skip to the final state of the current step |
| PQ12 | Street blocks | 3 (brick inn, timber warehouse, stone chapel), cycled |
| PQ13 | Fallback path | Pre-render the same Blender scenes to video plates plus sprite sheets in PixiJS if phase P4 misses budgets |
| PQ14 | Audio middleware | Howler.js or Web Audio via `{{ENGINE_AUDIO_API}}` |

## 4. Structure of this prompt

- **Part A: Game design and math** (symbols, features, math model, RNG and compliance). Sections A1 to A4.
- **Part B: 3D presentation and animation** (world, street set, characters, animation standards, camera, timelines, pipeline, rendering, integration). Sections B1 to B12. Section 0.1 covers the attachments.
- **Section 5: Work plan** in two tracks (G = game and math, P = presentation) with stop gates.
- **Sections 6 to 10:** reports, tests, acceptance, self-check, sources.

---

# PART A: GAME DESIGN AND MATH

## A1. Symbols and grid behavior

All names are original placeholders. Rename freely but keep roles.

### A1.1 Low pays (1x1, props, any row)
`L1` Spent Shell, `L2` Storm Lantern, `L3` Torn Journal, `L4` Salt Ward Coin

### A1.2 Mid pays (1x1 monsters, row-locked)
| ID | Name | Row rule | Behavior (presentation of a precomputed result) |
|----|------|----------|-------------------------------------------------|
| M1 | Gull-Wing Horror | **Top row only** | Lands by swooping in from the sky. On a win it flaps across the top row before being shot. |
| M2 | Tide Crawler | **Middle row only** | Crawls in from the right along the middle row. |
| M3 | Bottom Feeder | **Bottom row only** | Bursts up from the floor. |

Row locking is enforced in the reel data (symbol only exists at that row index), not just in the visuals. Math must account for it.

### A1.3 High pays (multi-cell giants)
| ID | Name | Size | Rule |
|----|------|------|------|
| H1 | Brine Priest | 1x2 vertical | Counts as its symbol on every covered row of that reel |
| H2 | Many-Mouthed Swarm | 2x2 | Counts on every covered reel and row |
| H3 | The Sunken Colossus | 1x3 full reel, stacks across adjacent reels | Premium. Full-reel stacks on reels 2, 3 and 4 in the same spin trigger Boss Hunt (A2.4) |

Define how oversized symbols interact with ways counting (each covered cell counts once per reel position) and how they are clipped at strip boundaries.

### A1.4 Special zombies (feature and power symbols)
| ID | Name | Role |
|----|------|------|
| W | Risen Deckhand | Wild. Substitutes for all pays. Never on reel 1 (`{{CONFIRM}}`) |
| Z1 | Bloated Revenant | **Burst zombie.** When shot, explodes and converts adjacent cells (orthogonal) into wilds for this spin |
| Z2 | Hollow-Eyed Ghoul | **Multiplier zombie.** Carries x2, x3, x5, x10 (weighted). Multipliers on a winning way are **added** (state clearly: added, not multiplied) |
| Z3 | The Lantern Bearer | Scatter. 3, 4, 5 trigger Night Watch free spins (8, 12, 16) |
| Z3E | Elder Lantern | Rare golden Z3 variant. Counts as Z3 for triggers and retriggers. Each Z3E in the trigger upgrades Night Watch (table in 6.2). Optional instant prize per Z3E: `{{ELDER_PRIZE}}` |
| Z4 | Cracked Sigil | Descent trigger scatter. 3 anywhere on reels 1, 3, 5 |

## A2. Features

### A2.1 Base game modifier: "Quickdraw" (random)
Random pre-spin event, `{{TARGET 1 in 40}}`: the hero fires into the grid and 2 to 5 random cells become wilds or Z2 multiplier zombies. Must be pre-selected from a weighted table and counted in base RTP.

### A2.2 Free spins: "Night Watch"
- Trigger: 3+ Z3. Target trigger rate **1 in 180 to 1 in 250** base spins.
- Madness meter: every Z1 or Z2 shot during the feature fills the meter. At 4, 8, 12: +2 spins and the background warps one level. **There is no global multiplier**: Bullet Holes replace it so the cap is not hit too often.
- **Bullet Holes (persistent cell multipliers):**
  - A cell gets "hit" when a monster in it (M, H, Z1, Z2) is part of a win or is shot as a zombie. Low-pay props never mark cells.
  - First hit marks the cell at x2. Each later hit on that cell doubles it (x2, x4, x8 ...) up to the GQ11 cap.
  - Holes persist for the whole feature, including through retriggers, and are never removed.
  - A winning way multiplies by the **sum** of the hole values it passes through, **added** together with any Z2 values on that way (same combine rule as Z2, stated in the help screen).
  - Oversized giants covering several holes follow GQ12. Sticky wilds sitting on a holed cell keep the hole.
  - Hole updates are applied after the spin's win is evaluated, so a hit only boosts later spins.
- **Elder Lantern upgrades** (by number of Z3E in the trigger, highest applies):

| Z3E in trigger | Upgrade |
|---|---|
| 1 | 3 random cells start with a x2 Bullet Hole |
| 2 | 6 random cells start with a x2 Bullet Hole |
| 3 or more | "Eclipse Watch": every cell starts with a x2 Bullet Hole |

  Pre-placed hole positions are drawn by the RNG at trigger time.
- Wilds that land become **sticky** for the rest of the feature.
- Retrigger: 3 Z3 = +5 spins. Cap total spins at `{{FS_CAP, default 50}}`.

### A2.3 Bonus: "The Descent" (original 3-column risk ladder)
- Trigger: 3 Z4. Target **1 in 300 to 1 in 500** base spins.
- Screen: three vertical shafts descending into the void, `{{FLOORS, default 10}}` floors deep. On each floor the player picks one of three hatches.
- Each floor, the outcome is drawn from a **per-floor weighted table** (not from the player's pick). Picks are cosmetic: the result is assigned to whichever hatch is chosen, so choice has zero EV impact.
- Outcomes per floor: `Ammo` (+ coin value in bet multiples), `Relic` (+ multiplier step), `Lurker` (ends descent unless the hero has a spare bullet), `Bullet` (grants one shield against a Lurker).
- Survival probability falls and prize step rises with depth. Publish the per-floor table in the math doc.
- **Collect option** (if GQ9 = yes): before each floor the player may bank the pot. Requirement: the EV of continuing from any floor must be **equal to or slightly below banking by a fixed, documented ratio**, so the decision is a disclosed gamble. If the jurisdiction forbids gamble mechanics, auto-play the descent to its predetermined end with no collect.
- Bottom floor reaches the max win cap pathway. Cap must be reachable and its probability reported.

### A2.4 Bonus: "Boss Hunt" (original tiered boss fight)
- Trigger: full-reel H3 stacks on reels 2, 3 and 4 in the same base spin. Target **1 in 400 to 1 in 600** base spins.
- Screen: the boss occupies reels 3 to 5 with a visible HP bar. Reels 1 and 2 (6 cells) respin as the hero's firing zone, showing only blanks, W, Z1 and Z2.
- Rounds: start with the GQ13 rounds. A respin that deals damage resets rounds to the start value; a respin with no damage uses one round. Zero rounds ends the bonus.
- Damage per respin: W = 1, Z1 = 2, then the total is multiplied by the sum of Z2 values landed that respin (x1 if none). All values from weighted tables.
- Boss tiers (HP and bounties are tunable defaults, names are original placeholders):

| Tier | Boss | HP | Bounty (bet x) |
|---|---|---|---|
| 1 | The Sunken Colossus | `{{~10}}` | `{{~50x}}` |
| 2 | The Hollow Leviathan | `{{~25}}` | `{{~500x}}` |
| 3 | The Thing Beneath the Lighthouse | `{{~60}}` | `{{~5,000x}}` |

- Killing a boss banks its bounty, refills rounds and brings in the next tier. Excess damage does not carry over (document if changed). Killing tier 3 ends the bonus.
- Payout = sum of banked bounties, capped at the max win. There is no player choice in Boss Hunt.
- Math: kill probability per tier must be solved exactly as a Markov chain over (HP left, rounds left) and cross-checked by sim.

### A2.5 Feature buy (if enabled)
| Buy | Price (bet x) | Entry |
|-----|---------------|-------|
| Night Watch | `{{~100x}}` | Guaranteed 3 to 5 Z3 trigger, no Z3E |
| Elder Watch | `{{~250x}}` | Night Watch with 1 or 2 Z3E guaranteed (weighted) |
| Eclipse Watch | `{{~1,000x}}` | Night Watch with 3 Z3E (every cell starts at x2) |
| The Descent | `{{~150x}}` | Guaranteed Z4 trigger |
| Boss Hunt | `{{~200x}}` | Guaranteed Boss Hunt trigger |

Each buy's RTP must be within `{{BUY_TOLERANCE, default ±0.5 pp}}` of the base game RTP and never lower than `{{FLOOR, default base RTP minus 0.5 pp}}`. Price = expected feature payout / target RTP, rounded, then retune weights to hit parity.

## A3. Math model requirements

### A3.1 Targets (main 96% model)
| Metric | Target |
|--------|--------|
| Total RTP | 96.00% (sim within ±0.05 pp, exact calc where enumerable) |
| Base game (incl. Quickdraw) | ~55 to 60% |
| Night Watch (incl. Bullet Holes and Elder Lantern) | ~24 to 28% |
| The Descent | ~5 to 7% |
| Boss Hunt | ~5 to 8% |
| Hit frequency (any win > 0) | 22 to 28% |
| Wins at or below stake share | Report separately (needed for LDW rules) |
| Volatility | High. Report per-spin standard deviation and a volatility index |
| Max win | 10,000x hard cap, ends the round when reached |

Splits are guidance. Report the final split exactly.

### A3.2 Paytable structure
- 3, 4, 5 of a kind for all pays. Pay ratios roughly geometric by tier: low pays 3oak 0.1x to 0.25x, premium H3 5oak `{{~25x to 50x}}` per way set.
- Pays expressed in bet multiples, with exact rational values stored in config, never floats in the source of truth.
- Explain how oversized and row-locked symbols change the effective symbol probabilities.

### A3.3 Model artifacts to deliver
1. Reel strips or weighted tables per reel, per mode (base, FS, buy variants), per RTP variant.
2. All feature weight tables (Quickdraw, Z2 multipliers, madness levels, Bullet Hole marking, Z3E weights and upgrade placement, Descent floors, Boss Hunt symbol and damage tables, boss HP).
3. RTP contribution breakdown by symbol, by feature, by multiplier.
4. Hit frequency, trigger frequencies, average feature win, win distribution buckets (0, 0 to 1x, 1 to 2x, 2 to 5x, 5 to 10x, 10 to 50x, 50 to 100x, 100 to 1,000x, 1,000 to 5,000x, 5,000x to cap, cap).
5. Probability of hitting max win (report as 1 in N), split by source feature. Expect most cap hits to come from Night Watch with Bullet Holes; flag it if one feature exceeds 80% of cap hits.
6. Bullet Hole report: distribution of final hole values per cell and per row (row-locked monsters heat rows unevenly).
7. Boss Hunt report: exact and simulated kill probability per tier, average bounty.
8. Confidence intervals: 95% CI on RTP using CI = 1.96 x SD / sqrt(N).

### A3.4 Simulation and verification
- **Exact calculation** for the base game by full cycle enumeration if `{{REEL_MODEL}}` allows; simulation for features.
- **Monte Carlo:** at least **1e8 base spins** per RTP variant and **1e7 rounds per feature buy**. Increase N if the 95% CI half-width exceeds ±0.05 pp.
- Seeded, reproducible, parallelizable. Log seed, build hash, config hash.
- Simulator must call the **same outcome code** as the game server, not a reimplementation.
- Regression test: any config change re-runs a fast sim (1e6) and fails if RTP drifts beyond tolerance.

## A4. RNG and compliance

- Use the engine's certified RNG via `{{RNG_INTERFACE}}`. No `Math.random` or language default PRNGs in outcome code.
- Unbiased range mapping (rejection sampling, no modulo bias).
- Outcome fully determined server side; client is presentation only. Support round recovery after disconnect, including Bullet Hole state, Z3E upgrade state, madness level and Boss Hunt HP, tier and rounds.
- Standards to design against (confirm current versions for target markets): GLI-11 and/or GLI-19, plus jurisdiction rules such as UKGC RTS (e.g. minimum spin cycle 2.5 s, no autoplay, no slam stop, no celebration of wins at or below stake), MGA, and others in `{{JURISDICTIONS}}`.
- Per-jurisdiction toggles: feature buy (each buy tier separately), Descent collect, autoplay, turbo, minimum spin time, RTP variant.
- Help screen must state RTP per variant, max win, how multipliers combine, feature rules, and that buy RTPs may differ.
- Malfunction voids all pays and plays.

---

# PART B: 3D PRESENTATION AND ANIMATION

## B1. World and art direction

- **Setting:** fog-drowned 1920s fishing harbor town at night: wet cobbles, crooked stone, brick and timber facades, braziers, oil street lamps, rain, sea fog.
- **Light story:** cold teal moonlight and fog fill the shadows. Warm amber lamps, braziers and room lights are the accents. Every monster is backlit from its room and rim lit so its silhouette reads against the dark.
- **State grades:** base = teal and amber; Night Watch = purple madness that warps more with each level; Boss Hunt = deep red.
- **Readability rules (non-negotiable):**
  - Every symbol is identifiable by **silhouette alone** at 120 px tall on a phone.
  - Each symbol owns a **signature color accent** (table in B4.2) that no other symbol uses as its main accent.
  - Value reads from **size, motion energy and light intensity**: props are still and small, mid monsters move, giants break the building, scatters emit their own light.
- **Concept source:** the attached `concept-art/` folder (street mood plates, hero, monsters, 3 bosses). Use it for mood, silhouette, palette and lighting intent only, under the rules in section 0.1. Framing and proportions on screen come from B6.0, never from the concept images.

## B2. Units, axes, naming

| Item | Standard |
|---|---|
| Units | 1 unit = 1 meter in Blender and Three.js |
| Axes | glTF is +Y up. Let the Blender glTF exporter convert (Y Up on). Characters face the camera along the anchor's forward axis |
| Transforms | Apply all transforms (scale 1, rotation 0) before export. No negative scale |
| Naming | `snake_case`. Meshes `geo_*`, materials `mat_*`, armatures `rig_*`, bones Mixamo-compatible names, anchors as in B3.2, clips as in B5.3 |
| Files | `assets/blocks/block_{style}.glb`, `assets/symbols/sym_{ID}.glb`, `assets/hero/hero.glb`, `assets/boss/boss_t{1..3}.glb`, `assets/fx/*` |
| Pivots | Characters: pivot at the feet. Props: pivot at the base contact point. Shutters and doors: pivot on the hinge |

## B3. Street set (Blender, modular kit)

### B3.1 Modules

| Module | Contents |
|---|---|
| Front facade x3 styles | Brick inn, timber warehouse, stone chapel. **3x3 grid of openings**: rows 1 and 2 windows, row 3 doors. Reels 2 to 4 |
| Side walls, left and right | 3 stacked openings: upper window, window, door. Left = reel 1, right = reel 5 |
| Street | Cobbles, curbs, puddles, braziers, lamps, crates, rain, fog cards |
| Room boxes | A shallow interior (0.8 to 1.5 m deep) behind every opening: back wall, a lamp, 2 or 3 props |
| Opening parts | Frame, glass (roughness about 0.1, subtle dirt map), shutters and door leaf as separate hinged objects |
| Breach kits | Pre-fractured wall chunks for H1 (window plus door), H2 (2x2) and the boss breach (reels 3 to 5) |

### B3.2 Anchors (named empties, exported)
- `cell_c{0..4}_r{0..2}`: symbol stand point and facing
- `lamp_c{c}_r{r}`: room lamp position
- `giant_H1_c{c}`: spans rows 2 and 3 (window plus the door below)
- `giant_H2_c{c}_r{r}`: top-left cell of a 2x2 front block
- `boss_spawn`, `cam_stop`, `cam_path_in` (spline points for the advance)

### B3.3 Modeling budgets [targets, verify in phase P4]

| Asset | Triangles LOD0 | Textures |
|---|---|---|
| One street block (all modules on screen) | 80k to 120k | Trim sheets plus tiling materials, 1 lightmap atlas 2048 |
| Mid monster (M, W, Z) | 15k to 25k | 1 set, 1024 |
| Giant (H1, H2) | 25k to 40k | 1 set, 1024 to 2048 |
| Hero (visible upper body) | 40k to 60k | 1 set, 2048 |
| Boss | 60k to 90k | 1 or 2 sets, 2048 |
| Low-pay prop | 1k to 3k | Shared 1024 atlas |

Texel density: about 512 px per meter for the street, higher on the hero and boss. Use trim sheets and tiling materials for the buildings rather than unique textures.

### B3.4 Lighting and bake
- Bake static lighting per block in **Cycles** to a lightmap atlas on a **second UV set** (TEXCOORD_1). Bake with all lamps lit at their "off" state, so a room lamp turning on is purely real-time.
- In Three.js, set the lightmap to use the second UV set (check the current property for UV channel selection in the installed version).
- Room lamps are **real-time point lights**, off by default and switched on per landing cell. Max **6 active** plus the muzzle flash. Fade older lamps out when more land.
- Dynamic objects (monsters, hero, boss) get lit by an **environment map baked from the block** (PMREM) plus the active lamps, so they pick up the street colors.
- Shadows: one shadow-casting light at most (the strongest room lamp near the action, or a moon contact shadow), soft and low resolution. Use blob or contact shadows for characters on the street.

## B4. Characters and symbols

### B4.1 Pipeline
1. **Meshy** image-to-3D from the concept art, on a **paid plan** (private license; the free plan is CC BY 4.0 with attribution).
2. **Meshy auto-rig** for humanoids, quadrupeds and creatures (Mixamo bone naming). Hand-rig or fix wings, claws, tentacles and the Swarm's mouths in Blender.
3. **Blender cleanup:** retopo or decimate to budget, bake normals from the high-poly model, fix UV seams, PBR metal-roughness, pack occlusion/roughness/metal (ORM), 2 LODs (LOD1 at 50%, LOD2 at 25%).
4. **Skinning:** max 4 bone influences per vertex, normalized weights, no zero-weight vertices. Bone count per character under 80 [target].
5. **Animate** (section B5), then **export** (section B7).

### B4.2 Symbol map

| ID | Name | Placement | Signature accent | Presentation |
|---|---|---|---|---|
| L1 to L4 | Spent Shell, Storm Lantern, Torn Journal, Ward Coin | Any cell | Brass, amber, oxblood, silver | Prop on the sill or doorstep, no creature |
| M1 | Gull-Wing Horror | Row 1 only | Bone white, red eyes | Clings to the window frame, wings spread |
| M2 | Tide Crawler | Row 2 only | Teal shell, red claws | Crawls up into the window, claws on the glass |
| M3 | Bottom Feeder | Row 3 only | Green lure glow | Bursts up through the doorstep cobbles |
| H1 | Brine Priest | 1x2 (rows 2 and 3) | Sea green and gold | Stands across window and door, wall between shattered |
| H2 | Many-Mouthed Swarm | 2x2 front | Bruise purple | Bursts through the wall |
| H3 | Sunken Colossus | Full-reel stacks | Abyssal teal | Triggers Boss Hunt |
| W | Risen Deckhand | Not reel 1 (`{{CONFIRM}}`) | Red WILD plate | Wild; steady glow when sticky |
| Z1 | Bloated Revenant | Any | Sickly green | Burst zombie: shockwave converts adjacent cells |
| Z2 | Hollow-Eyed Ghoul | Any | Pale lilac, amber plate | Multiplier value on a lit sill plate |
| Z3 | Lantern Bearer | Any | Purple robe, amber lantern | Scatter; the lantern is a real light |
| Z3E | Elder Lantern | Any | Gold | Gold scatter; brighter light floods the street |
| Z4 | Cracked Sigil | Reels 1, 3, 5 | Cyan crack glow | Descent scatter, only if Descent stays in the game |

### B4.3 Hero
- High detail only where the camera sees: hat, collar, back of head, shoulder, gun arm, hand, revolver. The lower body can be low detail.
- **Two-bone IK** on the gun arm; the hand target moves to the active cell anchor. Clamp aim to a cone (left 70 degrees, right 70 degrees, up 35 degrees).
- Rim light parented to the camera rig keeps his silhouette readable.
- Clips in B5.3.

## B5. Animation standards

### B5.1 The principles, applied to this game
| Principle | Rule here |
|---|---|
| Anticipation | Every big action gets a wind-up: 2 to 4 frames before a shot (the hammer cocks), 4 to 8 frames before a lunge, 12+ frames before a boss roar |
| Timing and spacing | Fast in, soft out for attacks. Slow in, fast out for emerges. Hold key poses for 2 to 4 frames so they read |
| Squash and stretch | Organic only (Z1 belly, Swarm mouths, fat on the Revenant). Never on bones of rigid parts. Never on the hero |
| Overlapping action and follow-through | Coats, robes, tentacles, wings and the lantern swing settle 4 to 10 frames after the body stops. Use secondary bones or spring dynamics baked in Blender |
| Arcs | Head and hand paths move on arcs; check with motion trails in Blender |
| Staging | One focal action at a time. The camera and dim pass push attention to the active cell |
| Exaggeration | Push hit reactions 20 to 30 percent past realistic so they read at 120 px |
| Solid drawing and appeal | Silhouette check: every key pose must read as a solid black shape |
| Secondary action | Breathing, twitching and drip loops on idles. The lantern flame flickers. The rain never stops |

### B5.2 Authoring rules
- **Author at 30 fps** in Blender. Export with sampling so the runtime interpolates smoothly at 60 fps or more.
- **In-place animation** (no root motion) for all symbols. The hero's advance is driven by the camera rig, not root motion.
- **Loops:** the first and last frames match exactly; check for pops at the loop point.
- **Contact frames** (gunshot, hit, foot plant, claw on glass) are listed per clip in `clip_events.json` (glTF has no event track): `{ "clip": "fire", "events": [{ "name": "muzzle", "frame": 2 }] }`.
- **Crossfades:** 0.15 to 0.25 s between idle and win, 0.05 to 0.10 s into hit, none into death.
- **No scale keys** on bones except where squash is intended; remove redundant keys before export.

### B5.3 Clip list and target durations

| Owner | Clip | Frames at 30 fps | Notes |
|---|---|---|---|
| Symbols | `emerge` | 12 to 20 | From the dark, ease-out; lamp ignites on frame 0 |
| Symbols | `idle` | 48 to 90 loop | Subtle; must not distract from other cells |
| Symbols | `win` | 18 to 30 | Lunge at the glass or roar; peak pose held 3 frames |
| Symbols | `hit` | 6 to 10 | Knockback 5 to 10 cm away from the hero |
| Symbols | `death` | 18 to 30 | Collapse, dissolve or burst; ends off screen or as a crumpled pose |
| Props (L) | `emerge`, `win` | 8 to 12 | Settle, then glint or rattle |
| Hero | `walk_advance` | 24 loop | Heavy, weighted steps; gun lowered |
| Hero | `aim_idle` | 60 loop | Breathing sway, tiny hand drift |
| Hero | `fire` | 6 to 8 | Recoil up and back, hammer and cylinder move |
| Hero | `reload` | 30 to 45 | Plays after 6 shots in long sequences |
| Hero | `flinch` | 8 to 12 | Lurker or boss roar reaction |
| Hero | `madness_1..3` | Additive layers | Head tic, breathing gets faster |
| Boss | `breach`, `roar`, `idle`, `hit`, `damaged_1`, `damaged_2`, `kill` | `breach` 45 to 75, `roar` 30 to 45, `kill` 60 to 90 | Damage states also swap material and decals |

### B5.4 Hit feel (runtime)
- **Hit-stop:** 40 to 60 ms on regular hits, 80 to 120 ms on kills, 150 to 250 ms on boss kills. Implemented by dropping the world time scale to about 0.05 (not 0); UI and flash timers keep running on real time.
- **Hit flash:** 1 to 2 frames of white or emissive pulse on the target material.
- **Muzzle flash:** sprite plus point light for 1 to 2 frames, plus a cylinder smoke puff.
- **Camera:** 2 to 4 cm recoil kick per shot; shake only on kills and win tiers, max amplitude 6 mm at 50 mm lens equivalent, decaying in 150 to 250 ms.
- **Shake model (trauma):** each event adds trauma (0 to 1), shake = trauma squared, offsets from smooth noise (not random per frame), trauma decays on real time. Reduced motion sets shake to zero.
- **Knockback:** the target slides 3 to 6 cm away from the hero on hit, then settles.
- **Win number** pops at the impact point and flies to the HUD win field.

### B5.5 Easing vocabulary (GSAP)
- Reveals and emerges: `power3.out` or `expo.out`.
- Anticipation wind-ups: `power2.in`.
- UI pops and win numbers: `back.out(1.7)`.
- Camera dolly: `sine.inOut`. Camera punch-in: `power4.out` in, `power2.inOut` back.
- Shake: noise-based, never sine-based.

## B6. Camera and presentation timeline

### B6.0 Screen layout and proportions (authoritative)

The attached `layout/hollow-watch-layout-16x9.png`, `layout/hollow-watch-layout-9x16.png` and `layout/hollow-watch-layout.json` define where everything sits on screen. All coordinates are normalized 0 to 1, origin top-left. The JSON wins over the images.

**16:9 (landscape, 1920x1080 reference):**

| Element | Normalized box or position | Notes |
|---|---|---|
| Hero | x 0.00 to 0.24, y 0.50 to 1.00 | Back to camera, right shoulder, head near the top of the box; about half the screen height |
| Hero muzzle (idle) | (0.25, 0.64) | Aim poses rotate from here; the arm never crosses an opening by more than 5 percent |
| Vanishing point, horizon | (0.53, 0.60), horizon y 0.60 | Eye height of the hero; camera pitched slightly up |
| Front facade (reels 2 to 4) | x 0.38 to 0.68, y 0.12 to 0.74 | Square to the camera |
| Front columns | x 0.40 to 0.46, 0.50 to 0.56, 0.60 to 0.66 | Equal width, equal gaps |
| Front rows | r0 0.22 to 0.34, r1 0.38 to 0.50, r2 (doors) 0.55 to 0.71 | Doors taller than windows |
| Left wall (reel 1) | near edge x 0.28, far edge x 0.36 | Recedes to the vanishing point; openings are quads in the JSON |
| Right wall (reel 5) | near edge x 0.78, far edge x 0.70 | Mirror of the left wall |
| Logo | x 0.02 to 0.20, y 0.02 to 0.08 | |
| Feature bar / Boss HP | x 0.40 to 0.80, y 0.02 to 0.08 | |
| Win banner | x 0.30 to 0.76, y 0.35 to 0.55 | Only during win tiers, may cover openings |
| HUD | x 0.30 to 1.00, y 0.90 to 1.00 | Balance, bet, win, spin, buy, menu |
| Safe area | x 0.05 to 0.95, y 0.05 to 0.88 | All readable UI and every opening inside it |

**9:16 (portrait, 1080x1920 reference):** a separate camera pose (`cam_stop_portrait`), not a crop. Front facade x 0.24 to 0.76, y 0.27 to 0.63; front columns 0.27 to 0.39, 0.44 to 0.56, 0.61 to 0.73; rows 0.31 to 0.39, 0.42 to 0.50, 0.53 to 0.62; side walls near edges at x 0.03 and 0.97, far edges at 0.22 and 0.78; vanishing point (0.50, 0.52); hero x 0.00 to 0.32, y 0.64 to 0.86; top bar y 0.01 to 0.07; HUD full width, y 0.86 to 1.00.

**Rules:**
1. At each `cam_stop`, every anchor `cell_c{c}_r{r}` (front face of its opening) must project inside its JSON quad within 0.02. Build `tools/check-layout.mjs` that projects the anchors with the real camera and fails on any miss, for both aspect ratios.
2. Monsters may lean out of their opening up to 25 percent of the quad size but never into a neighboring quad. Giants: H1 fills one column over r1 and r2; H2 fills a 2x2 block on the front facade only; their silhouette stays within the union of their quads plus 10 percent.
3. Boss Hunt: the boss breaks through the front facade, body centered on c2, bounded by the front facade box plus 15 percent above. The HP bar lives in the feature bar zone.
4. Hero, HUD, logo and feature bar never cover an opening (hero at most 5 percent, in every aim pose). Only the win banner may overlap openings, and only during a win tier.
5. Minimum opening size on the smallest supported device: 44 CSS px on the short side. Report the measured size per device.
6. During the advance, framing may drift; it must match the layout again on arrival before the first reel lands.

### B6.1 Camera
- `camera_rig` behind the right shoulder; hero in the lower-left third. Vertical FOV 40 to 50 degrees on 16:9; adjust framing for 9:16 so all 15 openings stay on screen.
- **Advance:** spline dolly from `cam_stop` to the next block's `cam_stop`, 1.2 to 1.8 s (`sine.inOut`), head bob 1.5 to 2.5 cm per step, fog thickens to hide streaming and clears on arrival.
- **Aim:** camera yaws up to 6 degrees toward the active target while the IK moves the arm.
- **Big win:** punch-in 10 to 15 percent, then ease back.
- All camera motion honors turbo, skip, minimum spin time and reduced motion.

### B6.2 Base spin timeline
1. **Advance** (camera, `walk_advance`, footsteps, fog).
2. **Land:** reels resolve left to right: reel 1 (left wall), 2 to 4 (front), 5 (right wall). Reel stop gap 120 to 180 ms. Every reel stop is a beat with its own sound. Per cell: shutters snap open or the door swings (6 to 10 frames), lamp ignites with 2 or 3 flickers, `emerge`, then a small dust or glass-tick sound.
3. **Anticipation:** only when the server outcome makes a trigger possible. With 2+ scatters landed, each remaining reel waits 0.8 to 1.5 s longer, the drone rises, all lamps flicker and the camera pushes in 3 percent.
4. **Resolve:** shots go in the order the outcome lists. Per shot: IK aim (100 ms), `fire`, tracer, hit-stop, `hit`, `death`, win number pops above the opening. 120 to 180 ms per shot, dropping to 80 ms with many targets.
5. **Win tiers** (thresholds in bet multiples, data-driven config):

   | Tier | Range | Presentation | Duration |
   |---|---|---|---|
   | None | at or below 1x | Amount only, short result sound, no celebration (UK and where required) | 0.5 s |
   | Small | above 1x to 5x | Hero shoots winners, count-up in the HUD win field | 1 to 1.5 s |
   | Nice | 5x to 15x | Plus winner idle flourish, small screen flash | 2 s |
   | Big | 15x to 50x | Win banner, ember fountain, music sting | 4 to 6 s |
   | Mega | 50x to 250x | Banner upgrades in place, camera shake, street reacts (lamps flare) | 6 to 9 s |
   | Epic | 250x to 1,000x | Upgrades again, color grade shift, giant silhouette in the fog | 9 to 12 s |
   | Max | 10,000x cap | Unique sequence | 15 s or more |

   The banner **upgrades in place**: when the count-up crosses a threshold it breaks into the next tier with a hit-stop and flash. Count-up eases fast to slow with a final thump, timed to land at the end of the tier. **First tap skips to the final value, second tap closes.** Never block the player.
6. **Settle:** non-winning cells dim (lamp to 30 percent) and close; no celebration for wins at or below stake where required.

### B6.3 Night Watch
- No advance. The camera holds at one block; shutters slam and reopen each free spin.
- **Bullet Holes:** projected decal on the opening frame plus a lit plate with the value (x2 to x256), heat colors bone, amber, orange, blood red. Persist through retriggers and recovery. Doubling: the plate punches up (`back.out`) and flashes.
- **Sticky wilds** stay in place with a steady glow.
- **Madness meter:** fills per Z1 or Z2 shot. At 4, 8 and 12: 150 ms hit-stop, shake, +2 spins banner and one warp step (distortion and purple grade).
- **Elder Lantern trigger:** pre-placed holes appear one by one with a flash before spin 1.

### B6.4 Boss Hunt
- **Transition:** the street shakes, lamps blow out, and the boss `breach`es through the front facade and right wall (reels 3 to 5) with the pre-fractured chunks.
- Reels 1 and 2 (left wall plus front column 1) are the firing zone and respin showing only blanks, W, Z1 and Z2.
- The hero fires once per damage source in the outcome. The HP bar (UI overlay) drains with a trailing damage bar.
- `damaged_1` below 70 percent HP, `damaged_2` below 35 percent, then `kill`, bounty banner and the next tier breaching in.
- Rounds counter in the HUD; resets on any damaging respin.

### B6.5 The Descent (only if kept)
Separate scene: three shafts going down, with hatches per floor. The pick is cosmetic; the result comes from the outcome.

## B7. Asset pipeline (exact steps)

1. **Blender export (glTF 2.0 binary):** Y Up on, apply modifiers, selected or collection only, include custom properties for anchors, export animations as separate actions (one action per clip, named per B5.3), sampling on, always sample animations, skins and shape keys on, cameras and lights off (rebuilt in code).
2. **Validate:** run the Khronos glTF Validator; zero errors before the next step.
3. **Optimize with `@gltf-transform/cli`** (pin the version):
   - Geometry and animation: `gltf-transform meshopt in.glb out.glb --level medium`
   - Data textures (normal, ORM): `gltf-transform uastc in.glb out.glb --slots "{normalTexture,occlusionTexture,metallicRoughnessTexture}" --level 4 --rdo --rdo-lambda 4 --zstd 18`
   - Color textures: `gltf-transform etc1s in.glb out.glb --quality 255`
   - Resize where over budget: `gltf-transform resize in.glb out.glb --width 1024 --height 1024`
   - Check every flag against `gltf-transform <command> --help` for the pinned version.
4. **Why KTX2:** WebP and PNG decompress to full size in GPU memory (a 4096 texture with mips is about 90 MB). KTX2 Basis textures stay compressed on the GPU (4 to 8x less memory, faster upload). Use ETC1S for color and UASTC for normal and data maps.
5. **Runtime loading:** `GLTFLoader` with `KTX2Loader` (transcoder path set, `detectSupport(renderer)`) and `MeshoptDecoder`.
6. **Automate** steps 2 to 4 in `tools/build-assets.mjs` so any artist export rebuilds with one command, and fail the build on validator errors or budget overruns.

## B8. Rendering, color and performance

### B8.1 Color management (follow exactly)
- Working space Linear-sRGB, `ColorManagement.enabled = true`.
- `renderer.outputColorSpace = SRGBColorSpace`.
- Color textures (base color, emissive) are `SRGBColorSpace`; normal, roughness, metal, AO are non-color; HDR environment and lightmaps are linear.
- With post-processing, convert to output exactly once (one output pass). A whole scene too bright means double conversion; too dark means missing conversion.
- Tone mapping: AgX or ACES Filmic; pick in phase P3 by comparing against the concept frames, then lock exposure per state.

### B8.2 Post stack (in order)
Depth fog (in materials) > bloom (threshold so only lamps, flashes and Z3E bloom) > state color LUT > tone mapping and output > vignette > film grain (subtle, animated). Quality tiers high, medium, low: low drops bloom resolution and grain.

### B8.3 Performance budgets [targets, measure on the device matrix]

| Item | Target |
|---|---|
| Frame rate | 60 fps desktop, 30+ fps stable on mid-range mobile, no frame over 50 ms during reveals |
| Triangles on screen | under 300k |
| Draw calls | under 150 (`InstancedMesh` for repeated props, merged static geometry) |
| Active real-time lights | 6 plus the muzzle flash |
| Texture memory | under `{{TEX_MEM_MB}}` (suggest 256 MB mobile) |
| Initial download | `{{INITIAL_MB}}`, everything else streamed |
| Memory over time | Flat after 500 spins (dispose geometry, materials, textures of unloaded blocks) |
| Shader compile | Precompile all materials at load (`renderer.compile` or equivalent) so the first spin never stutters |

Measure with `renderer.info`, Chrome DevTools Performance, Safari Web Inspector and Spector.js. If phase P4 misses budgets on the matrix, stop and propose the PQ13 fallback with a cost estimate.

## B9. Outcome to timeline contract

The RGS outcome drives a **pure function** `buildTimeline(outcome, state, settings) -> Timeline`. Same input, same timeline, always.

Example input (shape to confirm against `{{ENGINE_OUTCOME_API}}`):
```json
{
  "roundId": "r-000123",
  "mode": "base",
  "grid": [["M1","L2","M3"],["M1","H1","H1"],["Z3","W","L1"],["M1","Z1","M3"],["Z3E","M2","L2"]],
  "giants": [{ "id": "H1", "col": 1, "rows": [1, 2] }],
  "wins": [{ "ways": 1, "symbol": "M1", "cells": [[0,0],[1,0],[2,1],[3,0]], "amount": 2.40 }],
  "shots": [[0,0],[1,0],[2,1],[3,0]],
  "scatters": { "Z3": 1, "Z3E": 1 },
  "totalWin": 2.40,
  "next": null
}
```
Timeline steps: `advance`, `land(reel)`, `anticipate`, `shoot(cell)`, `winTier(tier)`, `settle`. Each step has a duration, an easing, the clips it plays and the sounds it fires. Recovery rebuilds state (block, Bullet Holes, sticky wilds, madness, Boss tier, HP, rounds) from the server state and jumps straight to `settle`.

## B10. VFX and audio

- **VFX:** muzzle flash, tracer, sparks, glass shatter, wall breach dust and chunks, stylized blood mist, Z1 shockwave, embers, rain streaks, lamp ignition flicker, Z3E light shafts. Particle counts capped per quality tier.
- **Audio cues** via `{{ENGINE_AUDIO_API}}`: footsteps per advance step, shutter and door per cell, lamp ignite, emerge per symbol, gunshot (3 variations), hit, death, win tiers, anticipation drone, madness level-up, boss breach and roar, ambience (rain, sea, distant bells). Music in layers on one tempo and key so they crossfade on the bar:

  | Cue | Layers |
  |---|---|
  | Base game | A: harbor ambience and low drone (always). B: bass and percussion (in during spins). C: melody (in on wins and after 2 scatters). Idles back to A |
  | Anticipation | Rising tension stem over the base |
  | Night Watch | Faster track, 3 intensity stems that add with madness level |
  | Boss Hunt / Descent | Heavier track, adds percussion per tier or floor |
  | Win stingers | One per tier, ending on the root note |

## B11. Engine integration (placeholders)

| Concern | Interface |
|---|---|
| Outcome from RGS | `{{ENGINE_OUTCOME_API}}` |
| Round state and recovery | `{{ENGINE_STATE_API}}` |
| Timeline sequencing | `{{ENGINE_TIMELINE_API}}` |
| Audio | `{{ENGINE_AUDIO_API}}` |
| Localization (all text, win plates included) | `{{ENGINE_I18N_API}}` |
| Jurisdiction toggles (turbo, autoplay, minimum spin, skip) | `{{ENGINE_CONFIG_API}}` |
| Math config loading (paytable, strips or weighted tables, feature tables, per RTP variant) | `{{ENGINE_CONFIG_API}}` |
| Certified RNG | `{{RNG_INTERFACE}}` |

## B12. Repository structure

```
/src
  /core        renderer, loop, quality tiers, resize, color setup
  /scene       blocks, anchors, lighting, streaming
  /actors      symbols, hero (IK), boss
  /timeline    buildTimeline, steps, easing tokens
  /fx          particles, decals, post
  /ui          Svelte HUD, banners, help screen visuals
  /audio       cue map
  /mock        mock RGS outcomes (section 5 list)
/assets        built glb, ktx2, audio
/tools         build-assets.mjs, check-layout.mjs, budget checks, screenshot tests
/layout        hollow-watch-layout.json (copied from the attachment, single source for framing)
/docs          DECISIONS.md, PERF.md, ORIGINALITY.md
```

---

## 5. Work plan and stop gates

Two tracks run in parallel after G1. The presentation track uses a **mock RGS** until the real outcome engine (G5) is ready. Stop after each phase and wait for my "approved". Every phase ends with the section 6 report.

### Track G: game and math
1. **G1 Questions and design summary:** sections 3.1 and 3.2 lists, a 1-page game design summary, a 1-page technical design, and the repo skeleton.
2. **G2 Math design doc:** symbol set, paytable, feature rules, target splits, approach to row-locked and oversized symbols, Bullet Hole and Boss Hunt state machines. No code yet.
3. **G3 Math model and simulator:** configs and sim report for the 96% model (A3.3, A3.4).
4. **G4 Variants and buys:** 94% and 92% models, every buy tier, with reports.
5. **G5 Outcome engine in the game server:** outcome generation, grid behaviors, features, recovery state, emitting the outcome JSON of B9. The simulator calls this same code.
6. **G6 Compliance pass:** per-jurisdiction toggles and help screen text (RTP per variant, max win, how multipliers combine, buy RTPs).

### Track P: 3D presentation
1. **P1 Mock RGS:** recorded outcomes for: no win, small win, big win, 2-scatter tease, Night Watch trigger with 0, 1, 2 and 3 Elders, retrigger, Bullet Hole cap, Boss Hunt all tiers and a failed hunt, Descent win and loss, max win, disconnect mid-round.
2. **P2 Greybox:** one block in blockout, all anchors, camera rig, advance, cubes as symbols, the full B6.2 timeline from the mock RGS, renderer comparison (PQ2). Build the block to the B6.0 layout and pass `tools/check-layout.mjs` in both aspect ratios. Deliver a screenshot of the greybox with the layout PNG overlaid at 50 percent. Gate: timing, camera, layout match and readability on a phone.
3. **P3 Look development:** one block fully modeled, textured and baked, post stack, tone mapping choice, state LUTs. Gate: side by side with the concept frames.
4. **P4 Quality bar symbol:** W (Risen Deckhand) end to end: Meshy, cleanup, rig, all clips, room lamp, shot, hit feel. First full budget measurement on the device matrix. Gate: this sets the bar for every other asset.
5. **P5 Full content:** all symbols, hero with IK and clips, the other two blocks, streaming.
6. **P6 Features:** Night Watch (holes, sticky wilds, madness, Elder start), Boss Hunt (breach, damage states, tiers), Descent if kept, feature buy flows.
7. **P7 Integration and ship:** switch from mock to the G5 outcome engine, VFX and audio pass, portrait layout, quality tiers, reduced motion, optimization, recovery tests, compliance visuals (minimum spin time, skip, turbo, LDW rule).

## 6. Report format per phase

- Markdown doc with headings matching this prompt. Tables for all numeric data. Config files as JSON with a schema; pays as exact rationals in config, never floats in the source of truth.
- **What changed** (files), **how to run it**, and for presentation phases **screen recordings** of each mock outcome.
- **Math phases:** RTP split, hit frequency, trigger rates, win distribution buckets, max win 1 in N by source, 95% confidence intervals, seed, build hash and config hash.
- **Presentation phases:** perf table with device, browser, fps (average and 1 percent low), frame time, draw calls, triangles, texture memory and load time.
- **Assumptions made** and **Open risks** lists at the end of every phase.

## 7. Tests and QA

- **Math:** exact calc matches simulation for the base game; regression sim (1e6) on any config change fails if RTP drifts beyond tolerance; feature buy RTPs within tolerance.
- **Outcome engine:** unbiased range mapping, recovery of every state (Bullet Holes, Elder upgrade, madness, Boss HP, tier, rounds, Descent floor), malfunction voids pays.
- **Timeline:** `buildTimeline` is pure and deterministic (same outcome, identical timeline JSON). Grid mapping covers all 15 cells, giants and boss coverage. Row-locked symbols only appear in their row.
- **Visual regression:** fixed-seed screenshots of every mock outcome at key timeline steps; fail on unexpected diffs.
- **Soak:** 1,000 auto spins with turbo; memory and draw calls stay flat, no errors.
- **Recovery:** kill the tab at each timeline step; reload restores the exact state.
- **Device matrix:** every presentation gate from P4 on runs on all PQ7 devices.

## 8. Acceptance criteria

Game and math:
- [ ] Simulated RTP of each variant is within ±0.05 pp of target at 95% confidence, and exact calc matches sim for the base game.
- [ ] Each feature buy RTP is within tolerance of base RTP, and each Elder Lantern tier and buy tier is reported with its own RTP.
- [ ] Hit frequency, trigger rates and feature split fall inside the target ranges, or deviations are approved.
- [ ] Max win cap is enforced, reachable, and its probability is reported by source feature.
- [ ] Row-locked and oversized symbols behave identically in sim and game (shared code).
- [ ] Bullet Hole marking, doubling, cap and combine rules behave identically in sim and game and persist through retriggers and recovery.
- [ ] Boss Hunt exact kill probabilities per tier match sim within 95% CI. Descent collect EV ratio matches the documented value on every floor.
- [ ] All jurisdiction toggles work and respect `{{JURISDICTIONS}}`.

Presentation:
- [ ] Every outcome plays correctly, and nothing visual changes what is paid.
- [ ] All 15 cells map to the correct openings, including giants and boss coverage.
- [ ] `tools/check-layout.mjs` passes for 16:9 and 9:16: every anchor projects inside its B6.0 quad, hero and HUD never cover an opening.
- [ ] Street, monsters and hero share one lighting and color pipeline, with no pasted look.
- [ ] Every symbol reads by silhouette at its opening size on the smallest supported phone (at least 44 CSS px).
- [ ] Hit feel matches B5.4; timings match B5.3 and B6.2 within 10 percent.
- [ ] B8.3 budgets are met on the device matrix, or the fallback was approved.
- [ ] Turbo, skip, minimum spin time and reduced motion work per jurisdiction.
- [ ] Assets pass the glTF validator and the budget checker in `tools/`.

Both:
- [ ] All names, art, models and mechanics are original; the originality note lists inspirations as genres only.
- [ ] No em dashes anywhere in deliverables.

## 9. Self-check before replying

Before sending any phase, confirm: math totals add up; every placeholder you relied on is in the questions or assumptions list; no value was invented for a `{{PLACEHOLDER}}`; every API was checked against the pinned versions; every number was measured or computed, with the method stated; the reply follows section 6.

## 10. Reference sources (checked 2026-11-27)

- Stake Engine frontend stack (Three.js accepted, static build): https://stakeengine.github.io/docs/docs/architecture/frontend-stack
- Three.js color management: https://threejs.org/manual/en/color-management.html
- Three.js 2026 state (r187, WebGPURenderer with WebGL 2 fallback, `RenderPipeline` rename): https://www.utsubo.com/blog/threejs-2026-what-changed
- glTF-Transform CLI commands: https://www.npmjs.com/package/@gltf-transform/cli
- Texture formats for the web (KTX2 ETC1S vs UASTC, GPU memory): https://www.donmccurdy.com/2024/02/11/web-texture-formats/
- Meshy auto-rigging (body types, presets, export, license): https://www.meshy.ai/features/ai-auto-rigging
- Hit-stop reference values: https://uhiyama-lab.com/en/notes/godot/hit-feedback-hitstop/
