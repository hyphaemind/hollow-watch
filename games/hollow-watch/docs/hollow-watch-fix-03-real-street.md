# Hollow Watch fix 03: rebuild the street so it reads as real

The layout has changed, and this replaces fixes 01 and 02 where they conflict. The three-wall layout (left wall, front block, right wall) is retired: its side walls cannot be built with correct perspective, which is why they look splayed and fake. The new layout is `layout/hollow-watch-layout.json` version 2, together with master prompt section B6.0 (updated).

## New scene
- Five narrow terraced houses on a gently curved street, one house per reel. Rows are dormer, first floor window and street door.
- Build everything in meters from the JSON, then place the camera from the JSON. Never bend walls to fit the screen.
- The camera has **zero pitch and zero roll**, and frames with a lens shift, so all verticals stay vertical.

## Why the current build does not look real (fix all of these)
1. **Splayed walls and leaning verticals.** Fixed by the new layout and the zero-pitch camera.
2. **Empty corners and void.** Every corner gets scenery (JSON `fill`): rooftops, chimneys and sky with moon glow at the top; a lamp post or building corner on the left; the street bending into fog on the right; wet cobbles on the bottom. Add houses beyond the 5 grid houses on both sides, so the street continues out of frame.
3. **No age or wear.** Real old buildings are not clean boxes. Each house needs:
   - Edge wear and grime in corners, under sills and at the base of walls.
   - Rain streaks below windows, and moss and salt stains near the ground.
   - Sagging and uneven roof lines, with chimneys, gutters and downpipes.
   - Signs, a few posters, and broken or boarded panes.
   - Stone steps, boot scrapers and crates.
   - Wall thickness of at least 0.4 m, visible in every opening.
4. **Uniform lighting.** Light in a real scene is uneven. Required:
   - A moon key light with soft shadows.
   - Warm pools under each street lamp.
   - Spill from lit windows onto the street and the opposite walls.
   - Ambient occlusion in every corner.
   - Fog that thickens with distance.
   - Light rain streaks and a wet ground that mirrors the lights.
5. **Scale errors.** Use real dimensions (B6.0 rule 7). The hero is 1.80 m.

## Two ways to get there (I will choose; build only step A until I do)
- **A. Real-time only (current plan).** Three.js renders everything live. Expect "good game" quality, not photo quality, on a phone.
- **B. Hybrid pre-rendered (higher realism).** Because the camera is locked at each stop during play, the street is rendered offline:
  - **Plate:** Blender Cycles renders the street from the exact `cam_stop` cameras as a high-quality plate per stop and aspect ratio.
  - **Passes:** besides the plate, render a depth pass, a mask per opening, and one light-group pass per room lamp.
  - **At runtime:** the plate is the background, and the depth pass occludes the live 3D monsters and the hero. Lamp states are blended from the light-group passes, and the monsters are lit to match the plate's lights.
  - **Advance:** the walk between stops is a pre-rendered video.
  - This is how fixed-camera horror games got photographic backgrounds. Before committing, verify on the PQ7 phone the download size, the video decode cost, and the depth occlusion accuracy.

## Step A deliverable
The new street in greybox, then with materials and lighting, built to layout v2. Include the check-layout output for both aspect ratios, a screenshot with the layout overlay, and a grayscale screenshot. Then stop and wait for my A or B decision.
