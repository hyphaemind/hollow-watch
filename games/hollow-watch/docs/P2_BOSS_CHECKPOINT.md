# Hollow Watch P2: Boss Hunt playback checkpoint

**Development only, with recorded P1 books and a loopback play-money wallet.** This is a Boss Hunt slice, not signoff for P2 or the production feature pass.

## What changed

- The greybox accepts the three recorded clear cases and the failed hunt. It presents each book's firing grid, ordered shots, HP, remaining rounds, bounty and bank. The client does not calculate damage, wins or payouts.
- Boss playback reuses the Base timeline's ordered acknowledgments. The renderer and accessible HUD can reconstruct the already-acknowledged boss state after a reload; replay never debits or settles.
- Changes are restricted to `frontend/greybox/{README.md,index.html,main.mjs,scene.mjs,style.css,timeline.mjs,timeline.test.mjs}`. No mock book, RNG, paytable or normal title entrypoint changed.

## Verified in the studio checkout

```sh
G=games/hollow-watch/frontend/greybox
npm --prefix "$G" --workspaces=false test
npm --prefix "$G" --workspaces=false run check:layout
npm --prefix "$G" --workspaces=false run build
```

| Check | Result |
| --- | --- |
| Node timeline suite | 14 passed. All recorded Boss Hunt books, broken transitions, and Base cases exercised. |
| 1280×720 projection | 15/15 anchors; smallest opening 76.70 CSS px. |
| 608×1081 projection | 15/15 anchors; smallest opening 67.38 CSS px. |
| 360×640 projection | 15/15 anchors; smallest opening 45.09 CSS px. |
| Isolated Vite build | Passed with a large Three.js chunk warning. |

The headless Edge check used a loopback mock RGS and a real browser wallet client. Desktop replay reached the final tier's recorded bank, skipped and closed the result, and issued no wallet POSTs. Emulated portrait touch with reduced motion showed the recorded miss, round reset, and exhaustion. A portrait reload after the first bounty resumed Tier 2 without a second debit and settled once. The check saw no browser errors and verified that QA ports closed. The archive's `evidence/` contains the rerun's output and raw captures.

The archive is a studio overlay, not a standalone distribution. From a studio checkout with the mock RGS package installed, see `frontend/greybox/README.md` for launch commands. Select a case with the `Boss:` prefix, then choose Spin or Replay.

## Open risks

The boss and breach are placeholders; audio, the complete Base win choreography, and physical-phone performance are not verified here. Night Watch and Descent books remain intentionally unsupported in this greybox. This slice does not move the P3 gate or establish a renderer choice.
