# Hollow Watch — H1 browser regression check

This complements [the Blender/projection calibration](CAMERA_MATCH.md) with a comparison of **fresh pixels rendered by both engines**. The test uses the authored stop in `layout/hollow-watch-layout-v2.json` for each aspect. It does not change the playable greybox or the current H2 street work.

## Run

From `frontend/greybox/`, with Blender and Microsoft Edge installed:

```sh
npm ci
npm run check:camera -- "<path to Blender>" "<new output directory>"
```

The output folder must not exist; its parent must already exist. The command runs Blender headlessly, launches the installed Edge through `playwright-core`, and renders `qa/camera-match.html` on loopback.[2] Playwright is pinned as a development dependency; the test page is not part of the production bundle.

Three.js uses the layout's vertical FOV and exact canvas aspect. For an image displacement `(sx, sy)` measured right and down from the top left, the verified Three.js call is `setViewOffset(W, H, -sx*W, -sy*H, W, H)`.[1] The sign of `y` in the tentative layout note is not the sign passed to `setViewOffset`. The Blender side uses its existing measured `VERTICAL` sensor-fit conversion; no camera values in the layout were edited.

The command reads color-tagged marker centroids from the browser's WebGL drawing buffer. It compares those with Blender's independently rendered marker centroids. A missing, shared, extra, or displaced marker fails the gate. The JSON records the layout hash, renderer, coordinates, distances, and errors for both aspects; the four marker PNGs preserve the buffers as images.

## Local evidence

| Aspect | Drawing buffer | Three.js and Blender | Worst cross-renderer delta | Verdict |
| --- | --- | --- | --- | --- |
| 16:9 | 1920x1080 | 15/15 each | 0.581 px | PASS |
| 9:16 | 1080x1920 | 15/15 each | 0.417 px | PASS |

The limit was 1 px. An independent negative control shifted the live Three.js camera by 2 px, leaving the Blender image untouched; the same comparison rejected it. The production-mode greybox build, existing layout gate, and test suite ran locally. These results cover camera alignment in Edge with WebGL2 and offline Blender EEVEE only: no claim about the H2 plate, lighting, occlusion, WebGPU, or physical phones.

## Sources

[1] https://threejs.org/docs/pages/PerspectiveCamera.html
[2] https://playwright.dev/docs/browsers
