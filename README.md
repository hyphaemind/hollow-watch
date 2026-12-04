# Hollow Watch

Harbor-noir FPS slot prototype in three.js that replays recorded rounds with no money involved.

- Live demo (head of main, 18 cases): https://arrojchino.github.io/hollow-watch/
- Previous live build (2026-11-27, 9 cases): https://arrojchino.github.io/hollow-watch/v1/
- Gameplay video and screenshots: `games/hollow-watch/docs/media/`
- Status: `LEGAL_REVIEW_PENDING`. Development prototype only: no wallet, no bets, no random outcomes.

## Quick start

Requirements: Node 20+ (tested with Node 26.12.1) and a WebGL 2 browser.

```bash
cd games/hollow-watch/frontend/greybox
npm ci
npm test                 # node --test *.test.mjs  (140 tests at the head of main)
npm run dev:demo         # http://127.0.0.1:5173  recorded rounds, no server needed
npm run build:demo       # static build in dist/ (relative base, works from any sub-path)
npm run preview:demo     # serve dist/ locally
```

`npm run dev` / `npm run build` without `:demo` use Vite's default mode. In that mode the client expects the studio's local mock wallet (`studio rgs-mock hollow-watch`, port 8787) and embeds no recorded rounds, so use the `:demo` scripts from a standalone checkout.

Single-file offline build (one HTML with JS, CSS and audio inlined, what the release ZIPs contain):

```bash
node games/hollow-watch/tools/demo/build-portable.mjs games/hollow-watch/frontend/greybox out/
# out/package/Hollow Watch.html
```

Browser checks (Edge or Chrome through playwright-core; set `HW_BROWSER` to the browser executable if it is not Edge at the default Windows path):

```bash
node games/hollow-watch/tools/demo/verify-offline.mjs <dir-with-extracted/Hollow Watch.html> all   # every case, 1280x720 and 360x640, exact payouts, no network
node games/hollow-watch/tools/demo/rt-shot.mjs "<html>" big_win shots/big 1280 720 2700          # real-time screenshots
node games/hollow-watch/tools/demo/rec.mjs "<html>" video 1280 720 no_win,small_win,boss_tier_1   # gameplay video
```

## Recorded rounds

`games/hollow-watch/mock/outcomes.json` holds **18** recorded books. The client only animates them; payouts, order and acknowledgements come from the book.

| Group | Cases |
|---|---|
| Base | `no_win`, `small_win`, `big_win`, `two_scatter_tease`, `disconnect_mid_round` |
| Night Watch | `night_watch_0_elder` … `night_watch_3_elder`, `night_watch_retrigger`, `bullet_hole_cap` |
| Boss Hunt | `boss_tier_1`, `boss_tier_2`, `boss_tier_3`, `boss_failed` |
| The Descent | `descent_win`, `descent_loss`, `max_win` |

The head of `main` and the live demo expose all 18 in the **Case file** selector. The previous Pages build (2aea792, 2026-11-27, now at `/hollow-watch/v1/`) predates Night Watch and Descent playback and exposes only the 9 Base and Boss Hunt cases plus a base rotation.

## Versions

| Commit on main | What it is |
|---|---|
| `Studio greybox: Base game and Boss Hunt, 9 recorded cases` | Source line of the live Pages build. Snapshot of the studio checkout on 2026-12-02; it is newer than the Pages build (later Boss Hunt grade and portrait work), and the exact 2026-11-27 source was never committed anywhere. |
| `baseline: 18-case recorded demo` | Night Watch and The Descent playback, selector with all 18 cases. |
| `visual pass 1/2`, `Lantern pass` | Harbor-noir world, brass HUD and SVG symbol emblems, Boss Hunt alley, investigator, rain, foley audio. Matches release ZIP v4. |

## Where to edit

All paths are under `games/hollow-watch/frontend/greybox/`.

- **Facade and street**: `building-mass.mjs` (house masses, roofs), `facade-detail.mjs` (trims, sills, shutters), `world-textures.mjs` (procedural brick, plaster, cobbles), `world-rooms.mjs` (interiors behind the 15 openings), `street-dressing.mjs` (props), `world-atmosphere.mjs` (sky, moon, fog, lamp halos), `harbor-look.mjs` / `harbor-lamps.mjs` (lighting).
- **Symbols**: `ui-symbols.mjs` (SVG emblems shown on the cells, one per symbol code), `scene.mjs` (3D symbol actors inside the openings), symbol codes and meaning in `../../docs/brief/01-MASTER-PROMPT.md`.
- **Camera**: `camera-match.mjs` and `../../layout/hollow-watch-layout.json` (camera, opening rectangles per aspect); `layout.mjs` projects cells to screen. Check with `npm run check:layout`.
- **Animations**: `timeline.mjs` (beats and durations derived from each book), `main.mjs` (`playRound`, reel landing, count-up, banners), `ui-motion.mjs` (landing curve, count-up), `world-motion.mjs` (lamp flicker, window wake, rain), `world-investigator.mjs` (investigator pose, aim, recoil), `boss-grade.mjs` / `boss-portrait.mjs` (Boss Hunt grade and framed-portrait hit), `audio-sheet.mjs` + `cues.mjs` (sound cue sheet).
- **HUD**: `index.html`, `style.css`, `main.mjs`.

## Assets

- The playable build uses no external files: textures are generated in code, symbols are inline SVG, and audio is in `frontend/greybox/audio/` (processed ElevenLabs takes, see `audio/CREDITS.md`; not cleared for real-money use).
- Optional local art review: `npm run dev:demo` with `HOLLOW_WATCH_CC0_DIR` (CC0 PBR material pack with `materials.json`) and/or `HOLLOW_WATCH_HARBOR_DIR` (Blender harbor exports) set serves those folders at `/cc0/` and `/harbor-local/`; `materials.mjs` uses them when present and falls back to procedural materials otherwise. The portable build always uses the fallback.
- Art masters: Blender generator scripts in `games/hollow-watch/assets/src/`, asset manifest in `assets/manifest.yaml`, Quixel Megascans sources in `assets_src/megascans/` (licensed third-party files, team use only, see its README), concept art in `concept-art/`, review renders in `renders/`.

## Layout

- `games/hollow-watch/frontend/greybox/` — client (three.js 0.187, Vite 8, plain ES modules), tests (`*.test.mjs`), `qa/` capture scripts.
- `games/hollow-watch/mock/outcomes.json` — recorded books.
- `games/hollow-watch/layout/` — camera and opening layout.
- `games/hollow-watch/docs/`, `games/hollow-watch/design/` — brief, design spec, art direction, checkpoints.
- `games/hollow-watch/tools/` — layout check, asset tools, demo build/QA scripts (`tools/demo/`).
- `games/hollow-watch/math/`, `game.yaml`, `frontend/src/` — studio math (G3 calibration), title config and the studio template frontend; they need the full stake-slot-studio checkout (`hyphaemind/slot-template`) and are not used by the demo.
- `games/hollow-watch/assets/`, `assets_src/`, `concept-art/`, `renders/` — art pipeline and references.
