# The goal

One sentence, so any session can check whether a change serves it:

> **A stranger opens a URL on their phone, plays Hollow Watch, and believes they are
> standing in a fog-drowned harbour street where fifteen real windows open onto monsters,
> while the pays come from a 96 percent model that nothing on screen can influence.**

Everything else is a means. If a change does not move one of the gates below, it is not
progress, however good it looks in isolation.

## Why those three parts, and not others

**Believes they are standing in a street.** The grid is the street. That is the whole
premise and the only thing about this game nobody else has. A grid of sprites with a
street behind it is a different, worse game. Three separate rounds of work have been
thrown away for exactly this reason: flat panels with holes in them, read as flat panels
with holes in them.

**Pays come from a model nothing on screen can influence.** Without it the game is a toy.
With it, it is a slot that could be submitted. This is also the cheapest part to get
wrong invisibly, which is why it is measured in millions of rounds and not by eye.

**On a phone, from a URL.** A build that only runs on this desktop proves nothing. The
narrowest supported width is where readability actually fails.

## Gates

Each gate is a claim with a command that settles it. Nothing is ticked without the
command's output in the same session that ticks it. `status` is maintained by the loop,
never by recollection.

See `loop-state.json` for current status. The commands are the contract:

| Gate | Claim | Verify |
| --- | --- | --- |
| `math-rtp` | Simulated RTP within 0.05 pp of 96 percent at 95 percent confidence, exact calc agrees for the base game | `node games/hollow-watch/math/verify.mjs --rounds 5000000` |
| `math-features` | Each buy and each Elder Lantern tier reports its own RTP inside tolerance | `node games/hollow-watch/math/verify.mjs --features` |
| `math-caps` | Max win cap enforced, reachable, probability reported by source feature | `node games/hollow-watch/math/verify.mjs --caps` |
| `math-parity` | Row-locked and oversized symbols, and Bullet Hole rules, behave identically in sim and game | `npm --prefix games/hollow-watch/frontend/greybox --workspaces=false test` |
| `layout-anchors` | Every anchor projects inside its layout quad, 16:9 and 9:16, hero and HUD never cover an opening | `node games/hollow-watch/tools/check-layout.mjs` |
| `camera-match` | The Blender and runtime cameras agree within 1 px at both aspects | `assets/src/camera_match.py` then `tools/camera-match-compare.mjs` |
| `street-is-a-street` | The street reads as architecture, measured: opening contrast, wall relief, silhouette depth | `tools/opening-contrast.py` plus `tools/street-relief.py` |
| `plate-occlusion` | Live 3D inside a room is occluded by the window frame, with no shader errors | `node games/hollow-watch/frontend/greybox/qa/run-plate-test.mjs <packed> <out> <16x9|9x16>` |
| `symbol-reads` | Every symbol reads by silhouette at 44 CSS px, pairwise distinct | `node games/hollow-watch/tools/silhouette-check.mjs` |
| `budgets` | Draw calls, triangles and lamp count inside B8.3 on the device matrix | `hwp2-browser/run-greybox.py` |
| `perf-real` | 60 fps desktop, 30 plus fps mid phone, no reveal frame over 50 ms, flat memory over 500 spins | needs real GPU hardware, not SwiftShader |
| `public-demo` | The public URL serves the current build and asks for no wallet | `tools/check-public-demo.mjs` |
| `originality` | No copied names, art or mechanics; inspirations listed as genres only | `docs/ORIGINALITY.md` reviewed against the diff |
| `no-em-dashes` | No em dashes in any deliverable | `tools/check-no-em-dashes.mjs` |

Gates with no script yet are the loop's first job: a gate that cannot be run is a gate
that will be claimed instead of proven.

## How a round works

One bounded change per round, then the gate command, then the state file. Specifically:

1. Read `loop-state.json`. Take `next_action`. Do not invent a different one.
2. Make the smallest change that could move that gate.
3. Run that gate's command. Copy the numbers out as they came.
4. If the gate passes, mark it `verified` with the value and the date. If it fails, record
   the failure verbatim and set `next_action` to the narrower problem the failure exposed.
5. Append one line to `actions`, refresh `next_action`, write the file.

The loop is finished when every gate except `perf-real` is `verified`, and `perf-real` is
either verified on hardware or formally waived.

## What the loop must never do

- Tick a gate without that round's command output.
- Start a second thing because the first is hard. The state file has one `next_action`.
- Add a framework, a layer or an option that no gate asks for.
- Delete or force-push anything, or touch another title in the shared repository.
- Replace a measurement with an adjective. "Looks better" is not a gate.

## Standing lesson

Every expensive mistake in this project so far has the same shape: a convention assumed
instead of measured. Lens shift units. Depth planar or radial. Whether a browser keeps 16
bits of a PNG. Whether a light inside a solid box lights anything. Whether a test that
reported a pass had even drawn the image it was testing. The loop's real job is to keep
turning assumptions into probes.
