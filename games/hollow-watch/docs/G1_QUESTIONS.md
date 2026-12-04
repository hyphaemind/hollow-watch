# G1 - Approval questions

All values in this document are targets or proposals. Unanswered owner or platform inputs stay unset. See the [master brief](brief/01-MASTER-PROMPT.md) and [decision log](DECISIONS.md).

## 3.1 Game and math (GQ)

| ID | Decision | Recommended answer for G1 |
| --- | --- | --- |
| GQ1 | Grid | Keep 5 x 3. |
| GQ2 | Pay structure | Keep 243 ways, left to right. |
| GQ3 | RTP | Keep 96.00% as the brief target. Hold 94.00% and 92.00% outside standard Engine submission. The documented mode range is 96.0% to 96.7%.[1] Tune to the exact served RTP, not to a rounded simulation estimate. If the production build cannot sit at the boundary, return for approval of an in-band buffer. |
| GQ4 | Volatility | High (5 of 5 design tier). Measure standard deviation before claiming it. |
| GQ5 | Max win | 10,000x aggregate paid-round cap. Prove a reachable pathway and report cap odds by source. |
| GQ6 | Bet ladder and currency | `BET_LADDER`: use authenticated Engine config and wallet currency; no hardcoded production values. Confirm if a non-Engine override is required.[1][3] |
| GQ7 | Jurisdictions | `JURISDICTIONS`: owner to supply launch scope and any operator policy matrix. Until then, local development only; no jurisdiction assumed. |
| GQ8 | Feature buys | Keep as proposed modes; expose only where approved. Intersect brief parity bounds with platform eligibility per mode, never configure a buy below the platform floor.[1] |
| GQ9 | Descent Collect | Off for standard Engine. Cosmetic choices may only reveal a preselected result; a Collect button that changes payout is not a jurisdiction toggle on this platform.[9] |
| GQ10 | Reel model | `REEL_MODEL`: propose weighted placement tables with explicit board operations; validate finite enumeration or exact decomposition and SDK integration in G2. Standard contiguous strips with unrestricted stops do not enforce the requested row locks by themselves. |
| GQ11 | Hole cap | x256 per cell. |
| GQ12 | Giants and holes | Use the highest covered hole once per giant per winning way; document coverage and tie-breaking in G2. |
| GQ13 | Boss rounds | Start with 3; reset to 3 on any damage. No excess damage carryover. |
| GQ14 | Keep Descent | Yes, as a precomputed ladder, no payout-affecting choice. If cut, rebalance and prove cap reachability elsewhere. |
| GQ15 | Wild on reel 1 | `CONFIRM`: forbid naturally landed W on reel 1 in ordinary base and Night Watch. Allow W in Boss Hunt's specified firing pool. Confirm whether Z1 and Quickdraw may write a W on reel 1; recommend yes as explicit transformations, not natural lands. |
| GQ16 | Elder prize | `ELDER_PRIZE`: propose no instant prize. Keep the entry upgrade only. |
| GQ17 | Quickdraw, free spins, floors | Keep proposed targets `TARGET 1 in 40`, `FS_CAP` 50 and `FLOORS` 10. G2 must define ordering and trigger precedence before calibration. |
| GQ18 | Illustrative pay and tuning values | Boss HP/bounties, H3 pays and buy prices are nonbinding starting points, not production inputs. Use the brief's `BUY_TOLERANCE` and `FLOOR` inside the platform band. Confirm Night Watch and Descent as cap paths; the listed Boss Hunt bounties alone cannot reach the cap. |
| GQ19 | RNG and outcome authority | `RNG_INTERFACE`: propose Engine-managed weighted selection of precomputed books in production; separate local reproducible generator/simulator with shared rules. If a live outcome API is required instead, provide the alternate contract.[1][2] |

## 3.2 Presentation (PQ)

| ID | Decision | Recommended answer for G1 |
| --- | --- | --- |
| PQ1 | Three.js version | Propose exact `0.187.0`, the npm `latest` returned during G1. Installation and API smoke test belong to P2.[4] |
| PQ2 | Renderer | Begin with WebGPURenderer and its WebGL 2 fallback. Benchmark forced fallback and WebGLRenderer separately on the agreed devices.[5] |
| PQ3 | Post | RenderPipeline/TSL with WebGPURenderer; consider pmndrs `postprocessing` only for WebGLRenderer and after version checks.[6] |
| PQ4 | HUD | Svelte 5 HTML/CSS over the canvas. |
| PQ5 | Timeline | GSAP sequencing plus AnimationMixer for GLB clips. No dependency pin assumed until implementation checks. |
| PQ6 | Assets | GLB, Meshopt, KTX2. Validate before and after optimization; bundle required runtime decoders. |
| PQ7 | Devices | Owner to name `ANDROID_MODEL`, `LOW_ANDROID` and `IPHONE_MODEL` or delegate device selection. Include desktop Chrome/Safari/Firefox and the supported in-app browsers. |
| PQ8 | Framing | Separate 16:9 and 9:16 cameras. Approve narrow portrait reflow around the 44 CSS px rule and keep readable HUD content in visual-viewport safe insets; preserve original quads as the baseline reference. |
| PQ9 | Initial transfer | `INITIAL_MB`: propose a 20 MB transfer ceiling as a test budget inside the brief's suggested range. Confirm it, including the runtime and first playable block. |
| PQ10 | Minimum spin time | `MIN_SPIN_MS`: use authenticated `minimumRoundDuration` plus approved restrictions; don't ship guessed jurisdiction-specific timings.[3] |
| PQ11 | Turbo and skip | Keep the brief's 2x / 0.6 s proposal only where settings permit it. Skip must neither change payout nor bypass a required round duration. |
| PQ12 | Street blocks | Keep brick inn, timber warehouse and stone chapel. P2 proves one block first. |
| PQ13 | Fallback | Consider pre-rendered plates and PixiJS only if P4 fails and the owner approves the trade-off; not a second production track now. |
| PQ14 | Audio | `ENGINE_AUDIO_API`: inspect the shared audio adapter first; default to reusing it, not adding Howler by default. |
| PQ15 | Texture budget | `TEX_MEM_MB`: propose the brief's 256 MB mobile ceiling as a benchmark, not a device certification. |
| PQ16 | Content rating | `CONTENT_RATING`: keep adult characters and restrained stylized effects; owner/platform to determine rating. |
| PQ17 | Engine integration | `ENGINE_OUTCOME_API` and `ENGINE_STATE_API`: standard RGS via studio slot-core, pending P1 adapter check. `ENGINE_TIMELINE_API`: title-local pure builder. `ENGINE_I18N_API`: studio localization with platform launch language and social mode. `ENGINE_CONFIG_API`: title math config at build time; RGS config and approved policy at runtime. No private SDK endpoints assumed.[1][3][7] |
| PQ18 | Boss framing | Keep reels 1 and 2 legible as the firing zone. Treat reels 3 to 5 as breach/coverage; center the visible boss body on c2 inside the B6.0 bounds. Verify the staged distinction in P2. |

## Approval scope

Approve the Engine-compatible recommendations for G2/P1, or answer by ID with changes. Production gates for launch scope, final timing and content rating stay open without owner/platform input. Physical device names and budgets can be finalized before P2 benchmarking; they do not block a local mock event contract.

## Sources

[1] https://stake-engine.com/docs/faq (Engine FAQ)
[2] https://stake-engine.com/docs/math (Engine Math SDK)
[3] https://stake-engine.com/docs/rgs/wallet (Engine wallet endpoints)
[4] https://registry.npmjs.org/three/latest (Three.js npm latest metadata)
[5] https://threejs.org/manual/pages/webgpurenderer (Three.js WebGPU renderer guide)
[6] https://threejs.org/manual/pages/webgpu-postprocessing.html (Three.js WebGPU postprocessing guide)
[7] https://stake-engine.com/docs/approval-guidelines/game-replay-requirements (Engine game replay requirements)
[9] https://stake-engine.com/docs/approval-guidelines (Engine publication restrictions)

