# Hollow Watch - Technical design summary

G1 proposal, not an implementation. The factory scaffold is a starting point, not the title runtime.

## Authoritative outcome and replay

Use title-local code in `math/hollow-watch/` for the outcome rules, simulator and book generation. Under standard Engine publishing, generate books and weighted lookup tables ahead of time; the RGS selects a book at bet placement.[2] Do not add a custom live payout service or wire a client RNG unless a different platform contract requires changing this design. The served lookup distribution and the generator distribution are separately auditable.

Keep exact rational math inputs and explicit configured rounding when translating to book payout units. Reuse the studio's `RgsTransport`, `HttpRgsTransport`, `GameSession` and `ReplaySession` from `packages/slot-core`, subject to P1 adapter checks. Map validated book events into the B9 playback model without generating symbols, damage or payouts. Use authenticated bet config and the reported balance and currency; do not treat example values as an approved bet ladder.[1][3]

Record cell identities, giant coverage, modifier updates, paid wins and shot order in the outcome. At each checkpoint, reconstruct holes, sticky wilds, madness, boss tier, HP, rounds and the Descent pot from the book prefix. Bet-event acknowledgement records playback progress; it does not change the preselected payout.[3] Replays use recorded data without an authenticated betting flow.[7] Do not ship a fixture transport in the production entry point.

## Presentation and layout

Own title code under `frontend/src/`: renderer and loading, scene and actors, deterministic timeline, effects, HUD, audio and dev-only fixtures. `buildTimeline(outcome, state, settings)` is pure. Cosmetic PRNG seeded from a replay-stable round key affects visuals only. Reduced motion replaces camera travel with fades and suppresses shake; turbo and skip are constrained by the supplied policy for the target launch.

| Item | G1 proposal or target, not measured |
| --- | --- |
| Renderer | Start P2 with exact version `three@0.187.0`; npm listed it as `latest` at G1.[4] Benchmark WebGPURenderer with WebGL 2 fallback versus WebGLRenderer on the agreed Android matrix.[5] |
| Post and UI | TSL RenderPipeline for WebGPU.[6] The WebGL alternative and GSAP versions are pinned only after dependency checks. Svelte 5 HUD stays outside the canvas. |
| Runtime models | Blender to validated GLB; Meshopt geometry/animation and KTX2 textures. Keep decoders and game assets in the static build, not remote asset services. |
| Cameras | Separate landscape and portrait stop poses. Project each `cell_c{c}_r{r}` against the normalized layout quads and check opening occlusion; preserve one screen-space map across playback states. |
| Readability | At least 44 CSS px on the short side per opening and readable win text at 360 px. The current narrow portrait template needs an approved correction before P2 can satisfy both. |

P1 validates the adapter with mock outcomes and interruption cases. P2 proves both cameras, projection, timing and legibility with one greybox. P3 establishes materials and lighting; P4 proves one representative finished, rigged symbol and measures the agreed devices before multiplying content. Performance budgets are targets only until then.

## Sources

[1] https://stake-engine.com/docs/faq (Engine FAQ)
[2] https://stake-engine.com/docs/math (Engine Math SDK)
[3] https://stake-engine.com/docs/rgs/wallet (Engine wallet endpoints)
[4] https://registry.npmjs.org/three/latest (Three.js npm latest metadata)
[5] https://threejs.org/manual/pages/webgpurenderer (Three.js WebGPU renderer guide)
[6] https://threejs.org/manual/pages/webgpu-postprocessing.html (Three.js WebGPU postprocessing guide)
[7] https://stake-engine.com/docs/approval-guidelines/game-replay-requirements (Engine game replay requirements)
