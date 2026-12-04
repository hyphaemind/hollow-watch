# Hollow Watch P2 - Base win count checkpoint (B6.2)

**Development greybox only.** This closes the reward-count portion of B6.2, not P2 as a whole. The published demo still serves the earlier build.

## What changed

- `timeline.mjs` defines presentation ranks over integer hundredths. For a recorded payout above stake, the count allocates a visible interval to each crossed threshold and never exceeds the target. At and below stake the amount is shown without a celebration. Above the listed Epic range, the greybox keeps Epic until the exact cap to avoid an undefined gap; this is a presentation convention, not a new pay rule.
- `main.mjs` no longer puts the final subtotal in the HUD before starting the count. The same banner upgrades in place. The first press shows the recorded final amount and the second dismisses the result. If left alone, the finished result automatically dismisses. Reduced motion skips the numeric roll-up and banner animation, without changing what settles.
- `scene.mjs` keys the existing camera movement off the first visible banner instead of the final amount's tier; `style.css` distinguishes Big, Mega, Epic and Max banners without a full-screen flash. The motion and keyboard/press handling follow the local `motion` and `natural-interactions` guides.

## Verified

| Evidence | Result |
| --- | --- |
| Timeline tests | 16 passed; includes a pure presentation test for the recorded-cap count, ordered thresholds and the no-celebration boundary. |
| Camera check | 15 of 15 anchors in both poses, including 360 x 640 portrait with minimum 45.09 CSS px. |
| Local static desktop | A recorded 550.00x Boss Hunt result moved Big, Mega, Epic in order with no rollback; keyboard dismissed the final result. |
| Local static emulated portrait | Reduced motion showed 28.00x immediately, touch skipped and closed, and the recorded 0.00x case had no banner. |
| Loopback wallet browser regression | Base play, skip, replay, anticipation, renderer fallback, and reload/resume passed; reload did not debit twice and the active round settled once. Both child servers stopped. |
| Build | Default and public-preview-mode builds passed, with the existing Three.js chunk warning. The public-mode build was not uploaded. |

Run the local greybox from `frontend/greybox/README.md`. The projection command is `node games/hollow-watch/tools/check-layout.mjs`; the test command is `npm --prefix games/hollow-watch/frontend/greybox --workspaces=false test`. The browser trace and captures are in the scratch `hw-p2-count-evidence` and `hwp2-browser/evidence-count-wallet` folders.

No physical-phone benchmark, native WebGPU adapter, full reward art, sound or feature playback expansion was claimed. The Max path was tested in the count helper, not with a new playable feature book. G3 holds its prior status and candidate weights.
