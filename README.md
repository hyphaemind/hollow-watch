# Hollow Watch — recorded-round demo

Playable no-money demo of Hollow Watch, a harbor-noir FPS slot built with three.js, replaying 18 recorded rounds.

## Play

1. Download `Hollow-Watch-Demo-*.zip` from the latest release.
2. Extract it and open `Hollow Watch.html` in Edge or Chrome (WebGL 2). No server, install or internet needed.
3. Pick a round under **Case file** and press **Spin**. **Replay** repeats it; **Sound** toggles audio (off by default).

Rounds cover the base game, Night Watch (Elders, retrigger, bullet-hole cap), Boss Hunt (three tiers and a failed hunt) and The Descent (win, loss, max win).

## What this is not

- No wallet, bets, balances or random outcomes. Every result, payout and event order comes from `games/hollow-watch/mock/outcomes.json`; the client only animates it.
- Not a production or real-money build. Status: `LEGAL_REVIEW_PENDING`.

## Develop

```bash
cd games/hollow-watch/frontend/greybox
npm ci
npm test                                      # node --test *.test.mjs
npx vite --mode preview-public                # recorded rounds in the browser
npx vite build --mode preview-public          # static build in dist/
```

## Layout

- `games/hollow-watch/frontend/greybox/` — three.js scene (`scene.mjs`, `world-*.mjs`), HUD (`main.mjs`, `ui-*.mjs`, `style.css`), recorded timeline (`timeline.mjs`), audio (`audio-*.mjs`, `audio/`).
- `games/hollow-watch/mock/outcomes.json` — the recorded books.
- `games/hollow-watch/layout/` — camera and opening layout.

## Credits

Sound effects: ElevenLabs, processed for this demo (see `frontend/greybox/audio/CREDITS.md`); not cleared for real-money use. three.js is MIT licensed.
