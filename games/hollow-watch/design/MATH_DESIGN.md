# Hollow Watch | G2 math design

**Status:** Design candidate for the G2 review. No production parameters, calibration, simulation, measured rates or launch approvals. The master brief (A1 to A4, B9 and section 5) and accepted G1 recommendations govern this draft. All proposed pays, draw weights, numeric tuning parameters and tie-break rules below are provisional unless identified as a fixed design requirement. G3 is a separate gate.

## A1. Grid, placement and ways paytable

Coordinates are `(reel,row)`, one-based, with reels left to right and rows top to bottom. Wire coordinates may be zero-based as in B9; convert exactly once at the adapter boundary. A 5 x 3 board has 243 full-length row tuples. Three- and four-reel ways are paid without padding them to five reels. Every number in the table is an exact rational in units of one base bet `b`; each is exactly representable in hundredths of `b`.

| ID | Paying symbol | 3 | 4 | 5 |
| --- | --- | ---: | ---: | ---: |
| L1 | Spent Shell | 10/100 | 25/100 | 60/100 |
| L2 | Storm Lantern | 12/100 | 30/100 | 75/100 |
| L3 | Torn Journal | 15/100 | 38/100 | 95/100 |
| L4 | Salt Ward Coin | 20/100 | 50/100 | 125/100 |
| M1 | Gull-Wing Horror | 30/100 | 80/100 | 220/100 |
| M2 | Tide Crawler | 35/100 | 95/100 | 260/100 |
| M3 | Bottom Feeder | 40/100 | 110/100 | 300/100 |
| H1 | Brine Priest | 55/100 | 160/100 | 550/100 |
| H2 | Many-Mouthed Swarm | 70/100 | 250/100 | 950/100 |
| H3 | The Sunken Colossus | 100/100 | 450/100 | 3200/100 |

W (Risen Deckhand) substitutes for any listed pay symbol. Z1 (Bloated Revenant) bursts; Z2 (Hollow-Eyed Ghoul) substitutes like W and contributes its own multiplier if used. Z3 (Lantern Bearer) and Z3E (Elder Lantern) are equivalent for scatter counts. Z4 (Cracked Sigil) is Descent-only. W and all Z symbols have no stand-alone pay; Z3E has no instant prize. W and Z2 substitute in the cell they occupy, regardless of the named symbol's natural row lock or footprint. Substitutes never create a scatter or a giant identity.

### A1.1 Weighted placement candidate

The tables are integer weights. For a Bernoulli proposal of `w/1000`, Yes and No have weights `w` and `1000-w`. Each eligible proposal is a fresh draw; skip completely blocked proposals. Coordinates are sorted reel first, then row, whenever a uniform choice is required. The ordered operations below generate ordinary Base and Night Watch reveals. Bought entries use the feature states in A2.5, not a synthetic paying base grid.

| Step | Proposal and eligible geometry | Base Yes / 1000 | Night Watch Yes / 1000 |
| --- | --- | ---: | ---: |
| 0 | Reserve every existing sticky W cell, before any other placement | None | Deterministic |
| 1 | H3, one candidate per reel, all 3 rows; reels 2, 3, 4 | 125 | 18 |
| 1 | H3, same footprint; reels 1, 5 | 10 | 8 |
| 2 | H2, 2 x 2; top-left candidates `(2,1)`, `(2,2)`, `(3,1)`, `(3,2)` in that order | 14 | 16 |
| 3 | H1, 1 reel x 2 rows; each reel, rows 2 and 3 only | 24 | 28 |
| 4 | Z4, at most one per reel, on reels 1, 3, 5 only | 160 | 0 |
| 5 | Lantern, at most one per reel, any reel | 100 | 110 |

For steps 1 and 3, process reels 1 through 5. A giant proposal is eligible only if its entire footprint is empty and within the listed anchors. On success, reserve all its cells as one instance with a stable identity `(symbol,anchor)`. H3 instances on adjacent reels look stacked but remain separate giants. Precedence is sticky W > H3 > H2 > H1 > Z4 > lantern > single-cell fills. No clipping, wrapping, partial giant, resampling after a rejection, or strip boundary exists in this weighted model. H2 cannot extend off the front facade. Blocked lower-priority footprints disappear as a whole.

For steps 4 and 5, process the eligible reels in ascending order. A successful proposal uses one uniformly sampled empty row on that reel. For each placed lantern, draw its identity independently; the provisional `(Z3,Z3E)` weights are `(98,2)` in Base and `(94,6)` in Night Watch. A column may carry one Z4 and one lantern if there is room, never in the same cell. Finish with independent single-cell draws in every empty cell using the matching row and the mode weights below; renormalize after omitting W on reel 1. Omit the other two M symbols from each row, rather than draw and repair an illegal symbol. Night Watch has no Z4. There are no ordinary blanks, cascades or extra draws on a win.

| Single-cell fill | Base weight | Night Watch weight |
| --- | ---: | ---: |
| L1 | 26 | 26 |
| L2 | 24 | 24 |
| L3 | 22 | 22 |
| L4 | 20 | 20 |
| M1 on row 1, M2 on row 2, or M3 on row 3 | 30 | 32 |
| W on reels 2 through 5 only | 7 | 8 |
| Z1 | 3 | 5 |
| Z2 | 5 | 7 |

Every newly placed Z2 independently draws its face value from the following shared table, also used by Quickdraw and the Boss firing pool. Retain the draw with the cell in the outcome record.

| Z2 value | 2 | 3 | 5 | 10 |
| --- | ---: | ---: | ---: | ---: |
| Weight | 70 | 20 | 8 | 2 |

The listed integers are proposal or conditional weights, not observed cell frequencies. Row locks concentrate natural M support on one row. Giant cells are correlated within a footprint and each covered row is a separate way choice on that reel. Blocks, scatter availability, sticky state, and transformations change marginal frequencies; do not multiply independent cell marginals to estimate ways or triggers.

### A1.2 Board phases and settlement

1. Preselect the Quickdraw attempt and requested count in Base only. Generate the board, preserving giant IDs and original entries. Apply Quickdraw if selected. Take one snapshot for Z1. Every Z1 in that snapshot is shot, whether or not a way already exists. Find the union of its in-grid orthogonal neighbors (no diagonals or wrap), restricted to snapshot L, M or W cells. Replace all selected cells with W simultaneously. Existing W is unchanged. No recursion, second scan, scatter rewrite, Z2 rewrite or giant breakup. Z1 remains visible for the shot but cannot match a way. Quickdraw and Z1 may write W on reel 1; no ordinary natural W is allowed there. Every Z2 present after Quickdraw is also shot once, whether or not it is used in a way. Cosmetic actions do not reroll the grid.
2. For each pay symbol, find the longest consecutive run starting on reel 1 with at least one matching natural cell or substitute on every reel. If shorter than three, it pays nothing. Enumerate all distinct row tuples of that run, choosing one matching cell per reel. No award for a shorter length of the same symbol. Each giant cell is a valid choice, including H2 on both of its reels, but a giant never counts as extra reels beyond its footprint.
3. For a tuple consisting only of substitutes, suppress it if it is a strict prefix of any longer candidate tuple from step 2. For identical remaining coordinate tuples qualifying under multiple pay symbols, award only the highest paytable amount before multipliers; ties go to the earlier symbol in the paytable. Different row tuples are separate ways. A tuple needs no native symbol if it survives the substitute-only rule. Use the same rule for natural W, sticky W, transformed W and Z2.
4. For each candidate, add all selected Z2 face values and the applicable opening-of-spin hole values. Non-giant cells contribute the hole on their selected coordinate, if any. For each distinct giant instance touched by the way, contribute the highest hole across its entire footprint just once, even when two reels of the H2 are selected. If values tie, use the first coordinate in reel/row order as the audit source. Giant hole lookup does not add a selected cell or another shot. The multiplier is the sum if positive, otherwise 1. No implicit +1, no product, no global madness multiplier. For example, a selected Z2 of 3 and holes of 2 and 4 give an overall multiplier of 9. Multiply exact pay by the multiplier before cap clipping.
5. Settle raw winning ways in reel/row lexicographic tuple order (shorter prefix first), then paytable order for remaining ties. Keep per-way raw and credited amounts, and the canonical shot list. Positive credited ways identify monster targets. A selected M targets its cell; an H instance targets the first participating coordinate of the instance, once for presentation. Include each Z1 burst and Z2 shot once and no shot for a low prop. Order Z1 activation shots first, then other targets in coordinate order. Hole update eligibility uses participating cells, not the single aim point. A terminal cap does not cancel shots already recorded for that reveal, but prevents subsequent accounting or feature operations.
6. Base settles its grid first. On the surviving board, the eligibility predicates are: Boss Hunt = placed natural H3 on all of reels 2, 3, 4; Night Watch = at least three Z3/Z3E across distinct reels; Descent = Z4 on all of reels 1, 3, 5. Award only one feature, in order **Boss Hunt > Night Watch > Descent**. If Base reached the cap, award none. No queued runner-up, no scatter side pay. Night Watch checks only its lantern retrigger, and neither Boss Hunt nor Descent can launch another feature. Distinguish eligible from awarded triggers in reporting.

## A2. Feature rules and state machines

### A2.1 Quickdraw (Base only)

Provisional attempt weights are `1:39` for Yes:No. On Yes, request 2, 3, 4 or 5 targets with weights 45, 30, 17, 8. Select `min(requested, eligible)` uniformly without replacement from natural L/M cells. Do not target giants, existing specials or W; log zero actual mutations if no cells qualify. For each selected cell, the replacement weights `(W,Z2)` are `(75,25)`; assign new Z2 its own face draw. Apply the batch before the Z1 snapshot; both effects can write W on reel 1. A Quickdraw attempt is part of the Base RTP, not a separate entry or an incremental award.

### A2.2 Night Watch

Persist `(phase, awarded, remaining, played, entryLanterns, entryElders, hole[15], sticky[15], madnessCount, grantedThresholds, totalPaid, terminalReason)` and the recorded draws/events. Base and buy entries use the same Night Watch rules. Player inputs never change state math.

| Phase | Operation and next state |
| --- | --- |
| Enter | Entry lantern count 3/4/5 awards 8/12/16 spins. Start with zero played, no sticky cells, madness 0, and no granted thresholds. For 0/1/2/3+ Elders, seed 0/3/6/15 distinct cells at x2. Draw the subset uniformly without replacement when neither empty nor full. Three or more Elders is Eclipse Watch. All other cells start with no hole. Go to Reveal. |
| Reveal | If `remaining=0`, end. Otherwise decrement remaining, increment played, and draw the Night Watch board with sticky reservations. No Quickdraw. Resolve Z1, shots, ways and settlement using holes from the start of this reveal. Go to End on aggregate cap; otherwise go to Update. |
| Update holes and W | Take a union of Z1/Z2 shot cells and the cells occupied by M/H that participated in any credited winning way. Mark once per cell per spin, even if in multiple ways; giant coverage alone does not mark unselected rows. A hit changes no hole to x2, or doubles an existing hole up to x256. Existing holes persist even when a sticky W overlays one; a W does not itself score a hole hit. Add only naturally landed W to the sticky mask for later spins; Z1-created W lasts for this spin only. |
| Update madness and spins | Add one madness point per distinct Z1/Z2 shot, saturating at 12. Each newly crossed threshold 4, 8 or 12 advances one visual level and requests +2 spins once; process crossed thresholds ascending. Next, if at least 3 Z3/Z3E landed, request one +5 retrigger (same for 3, 4 or 5). No repeat Elder seeding, no reset of holes, sticky W or madness. |
| Schedule or end | For each request, grant `min(requested, 50-awarded)` and add the grant to both `awarded` and `remaining`. Record requested and granted amounts; madness level still advances at its threshold even if no spins can be granted. `awarded=played+remaining` and `awarded<=50`. Finish updates on the final spin; if it earns a grant, play it. Otherwise end at remaining 0. Never grant, apply a hole update, or continue after a cap settlement. |

### A2.3 The Descent

Keep the ten-floor ladder. There is no payout-changing Collect, cash-out or stop option. Before presentation the authoritative round selects the full reachable path. Automatic reveal and any of the three cosmetic hatches reveal the same next recorded outcome and the same payout. Skipping or closing the view cannot end the paid round early. Display one selected hatch reveal, not invented losing outcomes for other hatches.

Provisional per-floor weights are listed in outcome order. One draw per visited floor, no player-dependent draws. Ammo and Relic columns include their award values in `b` and integer multiplier points respectively.

| Floor | Ammo weight | Ammo value | Relic weight | Relic step | Lurker weight | Bullet weight |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 55 | 2 | 25 | 1 | 10 | 10 |
| 2 | 53 | 3 | 24 | 1 | 13 | 10 |
| 3 | 50 | 4 | 23 | 1 | 17 | 10 |
| 4 | 47 | 6 | 22 | 2 | 21 | 10 |
| 5 | 43 | 9 | 21 | 2 | 26 | 10 |
| 6 | 39 | 14 | 20 | 2 | 31 | 10 |
| 7 | 34 | 21 | 19 | 3 | 37 | 10 |
| 8 | 28 | 32 | 18 | 3 | 44 | 10 |
| 9 | 21 | 50 | 17 | 4 | 52 | 10 |
| 10 | 1 | 10000 | 16 | 5 | 73 | 10 |

State starts at `(floor=1, ammo=0, factor=1, shield=0)`. Ammo adds to ammo; Relic adds to factor; Bullet sets shield to 1 (no stockpiling). Lurker with a shield consumes it and advances without adding value. An unshielded Lurker ends the descent and banks the accumulated `ammo * factor`, possibly zero. After any other outcome, if the new pot meets the remaining round cap, bank to the cap and end; otherwise advance one floor, or bank `ammo * factor` after floor 10. The bank is paid once; displayed interim pot is not an award. The rising Lurker weight raises the unshielded risk, and every next floor is less reachable than the prior one. The final Ammo outcome is a provisional rare cap lane, not the expected prize for reaching the last floor. No collect-EV ratio applies because there is no payout-changing decision.

### A2.4 Boss Hunt

Reels 1 and 2 form a fresh six-cell firing zone each respin. Reels 3 to 5 are boss coverage, with no ways or symbol placement there. Natural W is legal in either firing reel. Use six independent draws from the firing table; Z2 values from A1.1. No Quickdraw, Z1 burst, hole or sticky effect in this mode.

| Firing cell | Blank | W | Z1 | Z2 |
| --- | ---: | ---: | ---: | ---: |
| Provisional weight | 86 | 5 | 4 | 5 |

| Tier | Boss | HP | Bounty in `b` |
| ---: | --- | ---: | ---: |
| 1 | The Sunken Colossus | 10 | 50 |
| 2 | The Hollow Leviathan | 25 | 500 |
| 3 | The Thing Beneath the Lighthouse | 60 | 5000 |

| Phase | Operation and next state |
| --- | --- |
| Enter | Tier 1, full HP, 3 rounds, no banked bounty; retain the triggering base payout in round state. |
| Respin | Compute raw damage `(count(W)+2*count(Z1)) * max(1,sum(Z2 values))`. Z2 alone does no damage. Record raw damage and applied HP loss `min(raw damage, HP)`. |
| Zero damage | Decrement rounds by 1. End on 0; otherwise respin with the same HP and rounds left. |
| Positive damage, no kill | Subtract applied damage and reset rounds to 3; respin. |
| Kill | Credit that tier's bounty through the aggregate cap ledger. End on cap or tier 3 kill. Otherwise load the next tier at full HP and 3 rounds. No excess damage carryover. |
| End | Report the sum of credited bounties. No bounty for partial damage; no additional award at exit. No player choice. |

Persist `(phase,tier,HP,rounds,creditedBounties,totalPaid,terminalReason)` and the recorded firing draws. Each positive-damage respin loses at least 1 HP; no more than three respins are needed either to hit or exhaust a current rounds counter. This bounds every trajectory without a separate forced timeout.

### A2.5 Natural buy valuation (G4, not priced in G2)

| Proposed mode | Entry law for valuation |
| --- | --- |
| Night Watch | Conditional natural awarded Night Watch entries with 0 Elders. Preserve the natural joint state mix, including 3/4/5 lantern counts. |
| Elder Watch | Conditional natural awarded Night Watch entries with 1 or 2 Elders. Preserve their joint weights with lantern count, not a uniform mix. |
| Eclipse Watch | Conditional natural awarded Night Watch entries with 3+ Elders. Preserve the natural 3/4/5 lantern-count mix; 3+ is one max upgrade bucket, not a new perk for 4 or 5. |
| The Descent | Direct floor 1 entry under the natural floor law. |
| Boss Hunt | Direct tier 1 entry under the natural firing law. |

Condition on awarded, not merely eligible, triggers when deriving entry mixtures. Start a bought round with zero base payout and full cap headroom, run the same continuation law without quota reweighting, and value the capped standalone feature payout `mu` in base-bet units. Do not divide an unconditional main-mode contribution by a raw scatter rate, or include any base-entry award in `mu`. Unrounded fair-for-target cost is `mu / targetBuyRTP`; resolve to an approved cost increment, recompute RTP as `mu / cost`, and report exact served weighted RTP as well. Use deterministic natural weighting rather than stochastic optimizer bands. Compare served versus natural mean, below-cost share and 10/25/50/75/90/99 percentiles. Parity is the brief's ±0.50 percentage points around the served base RTP intersected with the platform eligibility policy recorded in G1. If no permitted cost satisfies parity with the natural law, return to design for a reviewed change to price or declared entry parameters and remeasure; do not patch the reporting numbers. No SKU is approved for exposure; the brief's illustrative prices are not values.

## A3. Targets, cap and verification plan

### A3.1 Main-mode budget

All contributions below are design allocations of the base stake, not expected values calculated from the candidate draws.

| Source | Target contribution (percentage points) |
| --- | ---: |
| Base including Quickdraw and base ways on trigger rounds | 57.00 |
| Night Watch including Elder starts | 26.00 |
| The Descent | 6.00 |
| Boss Hunt | 7.00 |
| Total | 96.00 |

Intent: high volatility (design tier 5 of 5), target 22% to 28% for paid main rounds with positive payout. Brief target entry rates per paid main round are Night Watch 1 in 180 to 250, Descent 1 in 300 to 500, Boss Hunt 1 in 400 to 600. Compare these to awarded rates after precedence and cap. Keep 94.00% and 92.00% out of the standard Engine submission scope under G1. Do not claim an in-band served mode from a rounded estimate; if exact served 96.00% at the platform floor is not feasible, seek approval for an in-band buffer.

### A3.2 Aggregate cap and constructive witnesses

Set `C=10000*b` across the entire paid round, not per spin, way, feature or buy stake. Each nonnegative award consumes `credit=min(raw,C-totalPaid)`. At equality or overshoot, record the stage that consumed the last headroom and end the round immediately; do not emit later awards or request further draws. The terminal reason and sources are distinct from prior award attribution. Keep raw audit amounts separate from the credited payout, using exact hundredths of `b`; use a wide enough accumulator for uncapped intermediate values.

| Cap source example | Positive-weight construction, not an odds estimate |
| --- | --- |
| Night Watch | Trigger 3 Elders on a Base board without a higher-priority feature and with headroom, or enter Eclipse Watch directly. Before any sticky W exists, place H3 on all five reels on the first Night Watch reveal. The five distinct H3s each supply x2 once per way, additive for x10. All 243 row tuples pay H3 at 32x per way, so raw grid payout is 77,760x before truncation. |
| The Descent | Start with headroom. Draw Ammo on floors 1 through 9, then the floor 10 Ammo outcome. This path requires no shield, cannot end early on a buy, and the final Ammo alone meets full cap headroom. For natural entry, skip giants and modifiers, put Z4 on 1, 3, 5, and fill all other cells on reel 1 with L1 and on reels 2 through 5 with L2. This board pays no ways and awards Descent. The analogous no-pay Night Watch entry replaces those Z4s with three Elders and places no Z4. |
| Boss Hunt, combined with entry | The three bounties sum to 5,550x. Boss Hunt cannot reach cap alone, including on a direct buy. In Base, five natural H3s with no contributing modifier pay 7,776x and award Boss Hunt. For a positive-weight firing path, draw six W on every respin until each boss dies. The tier 3 bounty clips the round to the cap. Attribute that cap to Boss Hunt, not to Base. |

These examples prove support, not frequency or exhaustive cap source coverage. In G3, separately search for Base-only cap boards, and for each witness pin positive draw weights, phase order, payout ledger and cap source. Check exact-hit and overshoot with headroom, Base cap suppressing entry, and later awards skipped. If any one feature accounts for more than 80% of cap hits flag it as requested by the brief; report sampling uncertainty and compare with the expectation that Night Watch supplies most cap hits.

### A3.3 Exact and streamed verification (G3/G4 plan only)

- **Exact board baseline:** Treat weighted placement, attachment draws, uniform subsets and mutations as a finite ordered probability tree. Enumerate legal branches with rational transition mass, pruning blocked anchors and merging only equivalent states. Preserve enough layout information for cross-reel H2 identity, orthogonal Z1 adjacency and tie-breaks. Calculate the clipped Base grid return and joint law of `(awarded entry state or none, headroom)` with Base credits and cap source. For conditional buy composition, include lantern and Elder counts. Verify total mass 1 and use that joint law with continuation results, not an independent expected Base payout. First prove exact agreement on reduced weights/boards and deterministic witnesses; for the full board benchmark state-space/memory, exploit column/frontier decomposition and memoized equivalent continuations if necessary, and report any partition that remains simulated rather than claiming full enumeration. Validate the weighted-board hook and book encoding with the pinned SDK during G3, not in this document.
- **Exact Boss Hunt:** Enumerate or convolve the six independent cell laws into a joint law for `(count(W)+2*count(Z1), sum(Z2))`, then collapse to exact damage masses `q[d]`. For a tier kill probability `K(h,r)`, boundaries are `K(h<=0,r)=1` and `K(h>0,0)=0`. For positive HP and rounds, `K(h,r)=q[0]*K(h,r-1)+sum(d>0,q[d]*K(h-d,3))`. Evaluate in increasing HP, then rounds. Report both conditional tier kills on entry and unconditional reach/kill through preceding tiers; the product of uncapped tier kill probabilities gives uncapped cumulative kills. For paid-round bounty and cap probabilities, extend the recurrence to tier, rounds, HP and remaining headroom and absorb on cap. Compare each exact statistic with corresponding simulations using the matching denominator, with binomial intervals for kill probabilities and a mean interval for bounty.
- **Exact Descent:** Use backward recursion on `(floor,ammo,factor,shield,headroom)` with the ten floor weight tables. Each terminal returns credited bank and cap indicator. Derive survival, payout mass, and cap contribution given headroom, then compare with independent streamed rounds. Check every hatch choice and auto presentation against the same authoritative path, including recovery after a revealed floor.
- **Night Watch and complete rounds:** Check finite-state invariants and exact tiny cases, then stream full legs using the same rule implementation as the future generator/server model. Baseline IID natural draws: at least `10^8` paid Base rounds per in-scope RTP variant and `10^7` per buy when G4 is authorized; increase if the 95% mean half-width exceeds 0.05 pp. Use independent indexed streams derived from a recorded master seed by mode and logical round index, independent of worker scheduling. Record seed, sample count, build hash and config hash. Workers merge integer counts, payout sums and squares and fixed histograms, without retaining every round. For IID RTP, 95% half-width in fractional units is `1.96*SD/sqrt(N)` for returns normalized by mode debit; report as percentage points. For tight targets, require the interval to support the tolerance, not just a rounded point estimate. Run `10^6` seeded regression rounds on a config change and distinguish noise from drift with the baseline tolerance and uncertainty. Do not substitute fixture, forced-trigger or quota rates for natural estimates.
- **Rare cap risk:** Prefer exact mass for enumerable paths and exact served lookup weights for every cap book. If IID cap counts are sparse, stratify on objectively defined, disjoint entry/headroom or other generator branches with known masses; retain all residual strata, weight conditional rates by their original masses and report stratified uncertainty separately. No odds inferred from one constructive path or a forced cap distribution. Report `1/p` only for quantified `p`, alongside counts/intervals and source, and use a binomial upper bound rather than asserting impossible when IID observes zero hits. Reconcile a source's cap-only RTP contribution with `p_source*C/modeDebit` in consistent units. Independently replay each production book and match its payout to the corresponding lookup row before quoting exact served odds or RTP.
- **Report:** Per mode print target vs exact/estimated RTP and split with definitions, paid hit rate, `0<payout<=debit` share both per paid round and conditional on a hit, wins above cost, payout standard deviation and the design volatility tier. Report the descriptive 95% volatility index as `1.96*SD` on normalized returns (the mean CI divides this by `sqrt(N)`). Report eligibility, awarded entry rates, Elder subgroups, retriggers, feature mean, Boss tier metrics, and final hole value counts by cell and row. Use settled paid-round bins in base-bet units: `{0}`, `(0,1]`, `(1,2]`, `(2,5]`, `(5,10]`, `(10,50]`, `(50,100]`, `(100,1000]`, `(1000,5000]`, `(5000,10000)`, `{10000}`. For RTP by symbol, feature and multiplier, use mutually exclusive credited award rows tagged with originating stage, pay symbol or bonus award type, and effective multiplier; preserve Quickdraw and multiplier-component flags as separate overlapping diagnostic cuts. Cross-check the sum of credited components to the round and mode totals, with cap-attribution and trigger-precedence audits.

## A4 / B9. Authority, recovery and presentation boundary

The production architecture assumption is G1's Engine-weighted precomputed books. A seeded offline generator and simulator share outcome rules; production selection belongs to the Engine's approved RNG boundary. Do not use client or language-default outcome RNG. Map uniform bits to weighted integer ranges with rejection sampling to avoid modulo bias. Version the full math configuration, event semantics and simulation inputs; do not assume a private live endpoint. Bet ladder and currency come from authenticated Engine configuration and wallet data. `JURISDICTIONS` and owner/operator launch policy remain unknown: local development only. Per-mode buy exposure, runtime restrictions, release approval and any live `RNG_INTERFACE` or actual API shape are not decided here. Confirm applicable rules at the compliance gate; malfunction voids pays and plays as specified by the brief.

B9 is an intent contract, not a schema change. A book/logical outcome needs the initial reveal, giant IDs and footprints, ordered mutations with old/new cells and origins, final evaluation board, ordered canonical shots, way coordinates/amounts and multiplier sources, eligible and awarded triggers, feature transitions, cap attribution, and exact step and round credits. Include before/after feature state as needed to resume at an authoritative event index. Night Watch recovery includes holes, sticky mask, Elder state, madness, played/awarded/remaining and thresholds; Boss Hunt includes tier, HP, rounds and credited bounty; Descent includes floor, ammo, factor, shield and revealed records. Scatter and symbol effects are never reconstructed by the frontend. Round replay or disconnect must not redraw, recredit, or make a cosmetic hatch affect payout. Presentation can resume at the recorded state or skip animations without changing the ledger.

For B9 presentation labels (D10), use credited amount in base-bet units for the displayed tier, with this non-overlapping candidate: amount-only `[0,1]`, Small `(1,5)`, Nice `[5,15)`, Big `[15,50)`, Mega `[50,250)`, Epic `[250,1000]`, Epic extension `(1000,10000)`, Max only on an explicit aggregate cap event. The cap flag takes precedence over the amount bands, but celebration restrictions override any animation, including Max. For a buy compare those restrictions against the actual mode debit where required, not just one base bet. The above-Epic band is a presentation extension, not an award. The renderer consumes authoritative amounts and flags and never selects a payout.

## G2 gate and open risks

- This document is the G2 deliverable. Its arithmetic can be checked with exact rational/integer assertions on the paytable, allocation, floor weights and cap constructions. No model execution, simulated or measured stats, buy pricing, production code, fixtures, transport, or release work is part of this gate.
- The weighted tables, substitute-only tie rule, Z2 substitution, sticky-versus-mutation distinction, and floor economy need G3 validation. Giant correlations, high multiplier tails and feature conflicts can materially change feasibility. Treat every target as unproven until reconciled to exact results or uncertainty-qualified evidence.
- Full board enumeration, SDK integration and deterministic served weighting feasibility remain open. Confirm G2 rules before G3 configurations, tuned outcomes or simulation.

### Read-only arithmetic check

From the repository root, run this check in Bash. It parses the candidate tables and checks arithmetic only; it does not evaluate, sample or publish outcomes.

```bash
python - <<'MATH_DESIGN_CHECK'
from fractions import Fraction as F
from pathlib import Path

p = Path('games/hollow-watch/design/MATH_DESIGN.md')
doc = p.read_text(encoding='utf-8')
assert chr(0x2014) not in doc
rows = [[c.strip() for c in line.strip('|').split('|')]
        for line in doc.splitlines() if line.startswith('|')]
pays = {r[0]: tuple(map(F, r[2:])) for r in rows
        if r[0] in ('L1','L2','L3','L4','M1','M2','M3','H1','H2','H3')
        and len(r) == 5}
assert len(pays) == 10
assert all(len(v) == 3 and 0 < v[0] < v[1] < v[2]
           and all((100*x).denominator == 1 for x in v) for v in pays.values())
names = {'Base including Quickdraw and base ways on trigger rounds',
         'Night Watch including Elder starts', 'The Descent', 'Boss Hunt'}
budget = doc.split('### A3.1 Main-mode budget', 1)[1].split('### A3.2', 1)[0]
budget_rows = [[c.strip() for c in line.strip('|').split('|')]
               for line in budget.splitlines() if line.startswith('|')]
split = {r[0]: F(r[1]) for r in budget_rows if r[0] in names}
total = next(F(r[1]) for r in budget_rows if r[0] == 'Total')
assert len(split) == 4 and sum(split.values()) == total == F(96)
floors = [list(map(int, r)) for r in rows if len(r) == 7 and r[0].isdigit()]
assert [r[0] for r in floors] == list(range(1, 11))
assert all(sum(r[i] for i in (1,3,5,6)) == 100 and min(r[1:]) > 0 for r in floors)
assert all(a[5] < b[5] for a,b in zip(floors, floors[1:]))
assert all(sum(map(int, r[1:])) == 100 for r in rows
           if len(r) == 5 and r[0] in ('Weight','Provisional weight'))
bounties = [int(r[3]) for r in rows if len(r) == 4 and r[0].isdigit()
            and r[1].startswith('The ') and r[2].isdigit() and r[3].isdigit()]
assert len(bounties) == 3
cap = 10_000
base_h3 = 3**5 * pays['H3'][2]
assert base_h3 == 7776 and base_h3 * (5*2) == 77760 > cap
assert sum(bounties) == 5550 < cap
assert base_h3 + sum(bounties[:-1]) < cap <= base_h3 + sum(bounties)
assert sum(r[2] for r in floors[:-1]) < cap <= floors[-1][2]
print(f'{p}: exact split {float(total):.2f}%; paytable, weights, cap arithmetic and punctuation PASS')
MATH_DESIGN_CHECK
```
