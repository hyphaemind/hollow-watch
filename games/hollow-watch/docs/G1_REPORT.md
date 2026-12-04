# Hollow Watch - G1 phase report

Status: G1 deliverables ready for owner review. G2 and P1 have not started.

## What changed

- `games/hollow-watch/` was scaffolded with `studio new hollow-watch --title "Hollow Watch" --no-install`. Only title-local files were in scope.
- `design/GDD.md`, `design/TECHNICAL_DESIGN.md` and `design/ART_DIRECTION.md` record the game, integration and presentation proposals.
- `docs/G1_QUESTIONS.md`, `docs/DECISIONS.md` and `docs/ORIGINALITY.md` record decisions, threats to acceptance, constraints and proposals. No owner-only placeholder is set in a runtime config.
- The master brief and its README are stored under `docs/brief/`; the normalized JSON and companion diagrams are in `layout/`. No concept images were imported to runtime or sent to a provider.

## How to check

From the studio root:

```sh
.venv/Scripts/python -m studio_cli validate hollow-watch --profile development
```

This verifies scaffold consistency: schema, generated frontend metadata, template reel lock and manifest. It does not verify Hollow Watch's paytable, RTP, game rules, camera projection or compliance. No simulation, dependencies, scene, device check, or release was added at this gate. The diagrams are source data and not gameplay captures.

## Assumptions made

- The local studio is the intended in-house engine. All changes are local and development-only; `LEGAL_REVIEW_PENDING` remains set.
- The brief's illustrative numbers are design inputs, not implemented values. Default recommendations are opt-in at G1 approval and are not regulatory findings.

## Open risks

- Exact served RTP must fit the current platform range, including all enabled buys. Lower variants are outside standard scope without an exception. Scale offline Monte Carlo independently of the size of published books.
- A payout-changing Descent Collect does not fit the standard platform round contract. The proposal retains the feature, not the gamble.
- Approve a narrow-portrait layout adjustment, confirm device targets and settle the scene-safe/UI-safe distinction before P2.
- Prove 10,000x reachability, exact giant and sticky-hole ordering, trigger precedence, and the payout path for every modeled mode.
- Launch scope, content rating and operator policy stay pending. This is not legal or platform approval.
