# Hollow Watch - G2 and P1 checkpoint report

**Status:** Ready for review. G3 (math implementation and simulation) and P2 (greybox) have not started.

## G2: Math design

`design/MATH_DESIGN.md` specifies the candidate rational paytable, weighted placements, row locks, giant coverage, evaluation order, feature transitions, cap witnesses and buy valuation plan. Its embedded arithmetic check passed. The design allocations sum to 96.00%; this is a target, not a simulation result or the served RTP. Candidate rules and weights are not in `game.yaml` or in an outcome engine.

## P1: Mock RGS

| Evidence | Result |
| --- | --- |
| Coverage | 18 authored scenarios and 125 indexed events in `mock/outcomes.json` |
| HTTP suite | 5 tests passed, including one case sweep exercising every fixture through play, replay and settlement |
| Recovery | Two acknowledgments within the disconnect case returned the same active round and event cursor; a second play was rejected until settlement |
| Studio client | The compiled `slot-core` `HttpRgsTransport` passed authenticate, play, acknowledge, reconnect, replay and settlement over loopback |

`mock/serve.py` is an adapter for the shared development wallet, not a payout implementation. The test books are synthetic and may skip explicit portions of feature history using marked checkpoints. They are not G2 paytable replays, simulation evidence or production odds. No published artifact, external service or real-money wallet was used.

## Run it

From the studio root:

```sh
.venv/Scripts/python -m unittest discover -s games/hollow-watch/mock -p 'test_*.py' -v
.venv/Scripts/python games/hollow-watch/mock/serve.py --port 8787
```

See `mock/README.md` for endpoint examples and `mock/CASES.md` for fixture conventions. See `design/MATH_DESIGN.md` for its separate read-only arithmetic check. P1 records HTTP/JSON evidence; it cannot produce gameplay recordings before there is a scene. P2 will use these cases for visual playback, projection, timing and readability checks.

## Assumptions and open risks

- The owner's start instruction opened G2 and P1 using the G1 recommendations. G3 and P2 remain separate approval gates.
- Weighted-placement SDK compatibility, exact full-board enumeration feasibility, live game odds and all payout targets are unproven. Reconcile them in G3 and independently replay production books before reporting served math.
- The P1 wallet preserves client reconnect state while its process is running. It does not test persistence across a server restart or a production integration.
- Jurisdictions, content rating and actual launch device policy remain undetermined; no production defaults were inferred.
