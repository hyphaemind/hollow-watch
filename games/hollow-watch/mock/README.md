# Hollow Watch - P1 mock wallet

This is a loopback-only development tool, never the production game. [`outcomes.json`](outcomes.json) holds authored scenario books for the presentation team; [case and event notes](CASES.md) describe recorded checkpoints. `serve.py` swaps the normal production-file reader for a fixed case selector and reuses the studio wallet handler; it does not implement any Hollow Watch payout rules. Each slug is a mock-only mode returning exactly one book. The mode cost, balance, currency and bet configuration are local test values, not approved buy prices or real betting settings.

## Run from the studio root

```sh
.venv/Scripts/python games/hollow-watch/mock/serve.py --port 8787
.venv/Scripts/python -m unittest discover -s games/hollow-watch/mock -p 'test_*.py' -v
```

Start the server only for local integration. The tests start and stop their own loopback servers on ephemeral ports. For a manual request, authenticate first, then select a mode by the slug in `outcomes.json`:

```sh
curl -sS -H 'Content-Type: application/json' -d '{"sessionID":"hollow-watch-dev","language":"en"}' http://127.0.0.1:8787/wallet/authenticate
curl -sS -H 'Content-Type: application/json' -d '{"sessionID":"hollow-watch-dev","amount":1000000,"mode":"disconnect_mid_round"}' http://127.0.0.1:8787/wallet/play
curl -sS -H 'Content-Type: application/json' -d '{"sessionID":"hollow-watch-dev","event":"1"}' http://127.0.0.1:8787/bet/event
curl -sS -H 'Content-Type: application/json' -d '{"sessionID":"hollow-watch-dev","language":"en"}' http://127.0.0.1:8787/wallet/authenticate
curl -sS http://127.0.0.1:8787/bet/replay/hollow-watch/p1/disconnect_mid_round/1
curl -sS -H 'Content-Type: application/json' -d '{"sessionID":"hollow-watch-dev"}' http://127.0.0.1:8787/wallet/end-round
```

The authenticated response resumes the same active book at the acknowledged event index. It does not debit again; `end-round` settles once. Session data is in memory; disconnecting the client is tested, restarting the mock server is not persistent.

## Replay contract

- `schemaVersion: 1`; a case has a description, integer `payoutMultiplier` in hundredths of base stake, and ordered `events` with zero-based `index`.
- The book starts with `reveal` and a column-major 5 x 3 grid. Cell coordinates are `[column,row]`, zero-based. The book ends with `finalWin.amount`, matching the recorded payout multiplier.
- The wallet shape follows the existing studio handler: `round.state` is the event array, `round.event` is an optional acknowledged index as a string, and wallet money amounts are integer micro-units. The replay endpoint uses the slug and fixture ID `1` and returns the same array without wallet authentication.
- Treat the event fields as a mock presentation contract, not a frozen production event ABI. The scene consumes recorded actions/outcomes and must not evaluate wins or generate payout-changing actions.

P1 has no rendered game scene, so its evidence is the HTTP exchange and book assertions rather than a gameplay recording. P2 is the first visible playback gate.
