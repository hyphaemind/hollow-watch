# Hollow Watch - Decision log

G1. Proposed items are not owner approvals.

| ID | Status | Decision and reason | Alternative not selected at G1 |
| --- | --- | --- | --- |
| D01 | Applied to scaffold | Use the existing `stake-slot-studio` title factory. The brief requires an in-house engine and a static host. | New engine, duplicate infrastructure, or changes to shared packages. |
| D02 | Applied to source handling | Preserve master brief and normalized layout byte for byte; PNG and SVG are diagrams. Concept art remains in the original pack, outside runtime assets. | Tracing art or deriving camera layout from mood plates. |
| D03 | Proposed | Engine publication uses precomputed books and weighted lookup tables. Title generator and simulator share rules; playback has no payout logic.[1][2] | Separate custom live outcome server without an approved contract. |
| D04 | Proposed | Keep one in-band RTP family for standard Engine. Hold 94.00% and 92.00% and clip feature buy targets to platform limits.[1] | Submit out-of-band modes relying on undocumented exceptions. |
| D05 | Proposed | Keep The Descent, with a recorded payout and no payout-changing Collect. Preserve floor progression; choose automatic reveal or cosmetic input with documented replay behavior. Engine selects from a weighted set of recorded outcomes and does not allow mid-round cash-out.[2][9] | Mid-round cash-out or a separate paid round for every floor. |
| D06 | Proposed | Accept the layout as a framing baseline, not an override of legibility. In the literal 360 px portrait template, the center apertures are 43.20 CSS px wide, below 44 CSS px. Add an approved narrow-screen reflow before P2. Both HUD bands sit outside the diagram's safe box; constrain readable HUD content to viewport insets, not the diagram's scene-safe box. | Silently crop the landscape board, count device pixels as CSS pixels, or waive the minimum. |
| D07 | Proposed | Interpret A2.4 reels 3 to 5 as damage/breach coverage and B6.0 c2 as the visual boss body center; stage the body so firing reels 1 and 2 remain readable. Use the tier 2 name Hollow Leviathan from the master, not the concept filename. | Let lower-priority art override playable coverage or names. |
| D08 | Proposed | The three illustrative boss bounties add up to 5,550x, below the 10,000x cap. G2 must measure paid-round totals and demonstrate the cap via Night Watch and/or Descent; do not promise a Boss Hunt-only path under the illustrative bounties. | Silently raise bounties or label an unreachable payout as a cap win. |
| D09 | Proposed | Carry WebGPU, forced fallback and WebGLRenderer into the same P2 workload. Select from device results, not a renderer preference.[4][5] | Commit to a renderer or fallback based on desktop alone. |
| D10 | Open for G2/P2 | B6.2 leaves the above-Epic, below-Max amount band undefined and has shared boundary values. Define non-overlapping thresholds and coverage of that band. Base result must remain clear before any overlay, including reduced motion. | Assume an unspecified tier or let the frontend spin a new outcome to fit an animation. |
| D11 | Applied to intake; P2 action open | The JSON declares clockwise points, but the mirrored right-wall cells `c4_r0` to `c4_r2` are counterclockwise in both layouts. The coordinates stand; normalize orientation on read or use winding-independent containment in P2. | Rewrite source vertices or assume clockwise input. |
| D12 | Applied at P3 | Bake the look to a texture atlas, not to vertex colours. The vertex bake discarded every authored material (it kept only `diffuse_color`, the flat viewport swatch) and its lighting resolution was the vertex count, about a 300x300 lightmap for a whole street. The atlas also halved the mesh, since the subdivision only existed to host vertex light. | Keep vertex colours and raise subdivision, or project a stop-camera plate, which slides as soon as the camera advances. |
| D13 | Applied at P3 | Reproject the merged mesh into greybox space **after** the bake. Rescaling first moves the geometry away from the authored lamps and bakes the wrong falloff. Invisible in landscape, where the scale is 0.9991, and wrong in portrait, where it is 1.7264. | Bake the already reprojected mesh, as the first export did. |
| D14 | Applied at P3 | Write the atlas with `save_render`, so the scene view transform (AgX) is baked in and the unlit runtime material matches the reference render. | Save raw linear values and re-grade in the browser, which would need a tone-mapping pass the unlit material does not have. |
| D15 | Applied at P3 | Room lamps are two banks over columns 0/2/4 and 1/3; each bank holds only the newest opened reel and fades the previous one out before reassignment. The live-light ceiling is then structural rather than a runtime check, and sits under B3.4's allowance of six. | Light every landed cell and clamp the count at draw time. |
| D16 | Applied at P3 | Load one stop-camera pose on demand rather than both at start. Each GLB embeds its own atlas, so the old path downloaded 16.28 MiB to use at most 8.75 MiB. | Preload both poses to make an orientation change instant. |

| D17 | Applied at fix-06 | Layout v3 replaces the arc with a T junction, and the **grid screen box wins over the brief's field of view hint**. With the terrace fixed at z -17.0 and 17.40 m of openings, the requested box (x 0.26 to 0.90, y 0.13 to 0.72) is only reachable at vfov 43.25 deg at 16:9, not the 50 deg the brief suggested; 9:16 solves to 70.4 deg against a 75 deg hint. The two constraints are arithmetically incompatible and the box is what keeps the hero and HUD boxes clear of every opening, so 43.25 and 70.4 are now the official values. Owner approved the residual explicitly. | Keep 50 and 75 deg and let the grid sit smaller than the requested box, which shrinks the smallest opening and moves the grid toward the hero box. |
| D18 | Applied at fix-06 | Derive the layout JSON from the metres with `tools/make-layout-v3.py`, whose projector mirrors `tools/camera-match.mjs` line for line, rather than hand-authoring cells. A hand-written quad can disagree with its own `world_center_m` and the disagreement only shows up as a gate failure much later. | Hand-edit cells, which is how v1 and v2 were written. |

## Sources

[1] https://stake-engine.com/docs/faq (Engine FAQ)
[2] https://stake-engine.com/docs/math (Engine Math SDK)
[4] https://registry.npmjs.org/three/latest (Three.js npm latest metadata)
[5] https://threejs.org/manual/pages/webgpurenderer (Three.js WebGPU renderer guide)
[9] https://stake-engine.com/docs/approval-guidelines (Engine publication restrictions)

