# Hollow Watch - Game design summary

G1 concept, pending approval. See the [master brief](../docs/brief/01-MASTER-PROMPT.md), Part A and B6.

## Player experience

Patrol a 1920s harbor from over the Investigator's right shoulder. Every base spin advances one block. Shutters and doors open left to right, and silhouettes reveal the outcome before the Investigator automatically reacts to the recorded winners. Aiming is not an input. The player's role is to start a round, read the revealed board and follow the feature state, not improve the odds by shooting.

## Board and symbols

| Design target | Draft requirement |
| --- | --- |
| Board and pay direction | 5 x 3, 243 ways, left to right |
| Math | 96.00% main target, high volatility, 10,000x round cap; no measured RTP yet |
| Hit frequency | 22 to 28% of base spins; report wins at or below cost separately |
| Layout | Side walls hold reels 1 and 5; the front facade holds reels 2 to 4. Rows are upper windows, middle windows and street-level doors. |

L1 to L4 are props. M1 to M3 are row-locked flight, crawl and burrow monsters. H1 occupies a window and door on one reel; H2 occupies a 2 x 2 front-facade block; H3 fills a reel. Coverage is a server attribute and counts per covered cell in ways; how placement conflicts resolve belongs to G2. W substitutes for pays, Z1 converts adjacent cells when the recorded shot triggers a burst, Z2 contributes additive multipliers, and Z3/Z3E are Night Watch scatters. Z4 triggers The Descent if retained.

## Feature loop

| Feature | Trigger target or role | Readable state |
| --- | --- | --- |
| Quickdraw | 1 in 40 proposed, resolved before the base reveal | Changed cells are marked before the usual reel stops. |
| Night Watch | 1 in 180 to 1 in 250; 3, 4 or 5 scatters award 8, 12 or 16 spins | Sticky wilds, cell values and spins remaining stay visible; hits double that cell for later spins, not the current win. Madness gives extra spins without a global multiplier. |
| Elder Watch / Eclipse Watch | Elder Lanterns count as scatters and seed holes on entry | 1 or 2 Elders seed 3 or 6 cells; 3 or more seed all cells. Cap and optional immediate prizes require decisions. |
| Boss Hunt | 1 in 400 to 1 in 600; H3 stacks on reels 2 to 4 | Reels 1 and 2 reveal sources of damage. HP, tier and rounds left are visible. Damage refills rounds; a defeat banks a bounty and opens the next tier. |
| The Descent | 1 in 300 to 1 in 500 if retained; Z4 on reels 1, 3 and 5 | Show floor, pot and shield state. Recommended Engine version has cosmetic hatch choices and no payout-changing Collect. |

The proposed purchase entries are Night Watch, Elder Watch, Eclipse Watch, Boss Hunt and The Descent if enabled. G4 prices each eligible mode from its modeled payout and eligible RTP, not from the illustrative prices in the brief. Hold lower RTP variants outside the standard Engine submission unless approved as exceptions.

## Presentation and audio intent

A harbor bed carries through the round. Footsteps, shutter stops and reveals establish rhythm. Tease audio follows the recorded eligibility; hole doubling, madness, and boss transitions get separate cues. Do not stack celebration onto a result at or below stake in restricted modes. The balance and recorded win stay readable with audio off. G2 owns mathematical state and event order; P1 owns representative replay cases; P2 tests comprehension on the greybox.
