# Hollow Watch - G3 and P2 start

The owner's instruction to begin opens G3 (math implementation and simulation) and P2 (3D greybox), in parallel. G4 and P3 are not in scope. Keep the G1 launch and legal constraints in place.

## G3: provisional simulator

Implement weighted placements, settlement and feature transitions from `design/MATH_DESIGN.md`. Use exact integer payout units, versioned inputs and deterministic weighted sampling. First run a seeded reference sample and report the observed split, trigger rates, cap sources, sample size and uncertainty. The sample is a diagnostic, not a substitute for the full-size certification target.

Independent reference, run from the studio root:

```sh
.venv/Scripts/python games/hollow-watch/tools/check-feature-reference.py
```

This reads the provisional design tables and solves Boss Hunt and The Descent without using the simulator or mock books. It passed on the candidate tables. Compare the output to feature-only runs with full cap headroom before comparing total RTP. The high expected Descent bank warrants early calibration; confirm its actual main-mode contribution before changing weights. Do not infer exact Base RTP from feature values or a candidate allocation.

## P2: one greybox block

Use one dev-only Three.js block and the P1 local RGS. Verify left-to-right reveal, anticipation and book-driven win sequencing. Validate the same cell IDs in both camera framings and document the narrow-screen reflow instead of editing the source wireframes. Desktop/mobile browser evidence, reduced motion and renderer comparison are acceptance checks; neither a finished scene nor physical-phone performance is claimed at start. No final art or publishing.
