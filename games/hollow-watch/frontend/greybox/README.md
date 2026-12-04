# Hollow Watch P2 greybox

Development blockout, separate from the title's Svelte frontend and release build. The default build uses a loopback play-money wallet. The public recorded-round demo at https://arrojchino.github.io/hollow-watch/ uses no wallet or account.

## Public preview build

```sh
npm --prefix games/hollow-watch/frontend/greybox --workspaces=false run build -- --mode preview-public --outDir /path/to/preview/hollow-watch
```

Use an empty output directory, include `node_modules/three/LICENSE` as `THREE-LICENSE.txt`, and serve the directory as static files. The mode bundles only the supported P1 case events and uses the same timeline; Base rotation cycles through the recorded base cases, and the native selector lets players choose a specific case, including Boss Hunt. Withdrawals, odds, balances and buy flows are outside this demo. The status live region announces readiness, results and errors. The Vite base is relative so the build runs under a Pages subdirectory.

## Run from the studio root

```sh
npm --prefix games/hollow-watch/frontend/greybox --workspaces=false ci
.venv/Scripts/python games/hollow-watch/mock/serve.py --port 8787
```

In a second terminal:

```sh
npm --prefix games/hollow-watch/frontend/greybox --workspaces=false run dev -- --port 5198
```

Open `http://127.0.0.1:5198/` and pick a recorded case. **Spin** uses the loopback wallet; **Replay** reads the same book without debiting or settling. During a win count, Spin becomes **Skip count**, then **Close result**. **Round grid** exposes landed symbols as text. Stop both terminals when done.

- Default: `?renderer=webgl` uses `WebGLRenderer`.
- `?renderer=webgpu` tries `WebGPURenderer` with its automatic WebGL 2 fallback.
- `?renderer=fallback` uses `WebGPURenderer` with forced WebGL 2. The HUD names the actual backend.

### Brick Inn look study (local only)

Open `http://127.0.0.1:5198/?look=brick` for the procedural Brick Inn study. It uses WebGL 2 and defaults to AgX. Add `&tone=aces` for the tone-mapping comparison, or `&grade=night` / `&grade=boss` to preview alternate palettes on the same recorded Base case. These parameters are visual overrides, not feature implementations. The public preview excludes this module.

The study keeps the P2 cameras and openings, with procedural masonry, timber shutters, cobbles, and warm wall lanterns. It is not the P3 deliverable: the geometry is still based on the greybox, and the production block, baked lightmaps, state LUTs, and physical-device testing are not included.

```sh
npm --prefix games/hollow-watch/frontend/greybox --workspaces=false test
npm --prefix games/hollow-watch/frontend/greybox --workspaces=false run check:layout
npm --prefix games/hollow-watch/frontend/greybox --workspaces=false run build
```

## What this slice proves

- JSON quads cut actual holes in three planar facades and locate the named scene anchors. The right-wall source quads have opposite winding and are normalized before tessellation. Separate perspective stop cameras use distinct transforms and FOVs with aspect-specific calibrated geometry; this is one block topology in two framings, not a claim that one rigid production mesh already matches both templates.
- Portrait at 360 CSS px needs a layout deviation. The source front quads are only 43.2 CSS px across. The prototype slightly widens them and flattens the perspective slope of the side windows. At 360×640 the narrowest actual projected opening is 45.09 CSS px. The projection check includes every rendered opening corner against the source tolerance and checks a conservative projected hero bound in idle and every aim pose. Screens narrower than 360 CSS px are not certified.
- The P1 wallet returns the recorded reveal, cue, shot order, credits and final amounts. The client plays the sequence, acknowledges active rounds and presents the wallet-reported balance. It neither selects winning symbols nor calculates payouts. On reauthentication, an acknowledged prefix reconstructs the board and hits without charging or playing those beats again.
- **Boss Hunt blockout:** the three clear cases and the failed hunt use the P1 `bossStart`, `bossDamage`, `bossTierClear` and `bossEnd` events. A facade proxy opens up reels 3–5; reels 1–2 show the recorded firing grid and Z2 multiplier labels. HP, rounds (including resets), bounties and the bank come from the book. The impact beat moves a trailing HP bar unless reduced motion is requested. Resume restores the recorded state; Replay never touches the wallet balance.
- `responsive-design` guided the aspect-specific reflow and viewport sizing; `motion` guided the reduced-motion path and restrained effects; `expose-canvas-content-to-browser-features` guided the use of native DOM controls and a text grid instead of canvas-only controls.

## Open P2 work

This is a playable base and Boss Hunt vertical slice, not a full presentation gate signoff. Other feature books are rejected intentionally. The Boss Hunt breach and damage tints are placeholders, not the final fractured facade or rigged boss. The Base sequence has placeholder procedural sound; final audio, character IK, streaming to a second block, final VFX and full tier-specific choreography are not implemented. QA uses Edge with software WebGL on emulated viewport sizes, not real hardware. The Android device matrix and final renderer choice are still open. The isolated build emits a Three.js chunk-size warning; no distribution was built into the title's normal release flow.
