# Hollow Watch browser demo

[Play on GitHub Pages](https://arrojchino.github.io/hollow-watch/) · [Game design](../../design/GDD.md) · [GitHub Actions](https://github.com/hyphaemind/hollow-watch/actions/workflows/ci.yml)

## GitHub build

[Hollow Watch CI](https://github.com/hyphaemind/hollow-watch/actions/workflows/ci.yml) runs on pull requests, pushes to `main`, and manual requests. It builds the static browser demo, checks the window layout, and replays all 18 recorded cases in Chromium at desktop and portrait sizes. The `hollow-watch-pages` artifact contains only the site files and their license notices. GitHub Pages serves the published contents at `/hollow-watch/`.

## Case file

[Recorded books](../../mock/outcomes.json) supply event order and awards. The browser presents the outcomes.

| Group | Cases |
| --- | --- |
| Base | No win, small win, big win, two-scatter tease, and a connection interruption |
| Night Watch | Zero to three Elders, retrigger, and the bullet-hole cap |
| Boss Hunt | Three tiers and a failed hunt |
| The Descent | Win, loss, and maximum win |

## Project map

| Area | Source |
| --- | --- |
| Scene and lighting | [Facade](building-mass.mjs), [textures](world-textures.mjs), [atmosphere](world-atmosphere.mjs), [lamps](harbor-lamps.mjs) |
| Symbols and camera | [Emblems](ui-symbols.mjs), [3D actors](scene.mjs), [camera matching](camera-match.mjs), [opening layout](../../layout/hollow-watch-layout.json) |
| Animation and sound | [Timeline](timeline.mjs), [investigator](world-investigator.mjs), [world motion](world-motion.mjs), [audio cues](audio-sheet.mjs) |
| UI | [HUD markup](index.html), [styles](style.css), [round controller](main.mjs) |
| Visual and audio assets | [Art credits](art/CREDITS.md), [audio credits](audio/CREDITS.md), [asset provenance](../../docs/ASSETS.md) |

## Studio and QA references

- `npm run build:demo` invokes Vite’s recorded mode. The default Vite mode is for the studio mock wallet on port 8787. The Pages artifact comes from the recorded mode.
- [Capture and playback tools](../../tools/demo/) support videos, timed captures, and portable QA archives. Set `HW_BROWSER` to use a specific Chromium executable for playback checks.
- Optional art-review inputs use `HOLLOW_WATCH_CC0_DIR` and `HOLLOW_WATCH_HARBOR_DIR` on the studio’s development server. The Pages build uses bundled art. [Megascans source files](../../assets_src/megascans/README.md) are licensed for team use and stay out of the Pages artifact.
- [P2 checkpoint](../../docs/G3_P2_CHECKPOINT.md) records the original blockout and its layout constraints. [Gameplay media](../../docs/media/) keeps the captured versions for reference.
