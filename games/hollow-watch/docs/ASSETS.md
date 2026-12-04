# Hollow Watch: third-party assets

Every entry here is CC0 1.0, so it can be used, modified and redistributed without
attribution. The credit is recorded anyway, because a published game needs a defensible
provenance trail and the review in `docs/LICENSING_AND_IP_REVIEW.md` depends on it.

No asset from an existing commercial game is used as a reference input to any generator.

## PBR material sets (step 3)

Fetched by `tools/fetch-cc0-materials.py`, which queries the ambientCG API, downloads the
1K JPG pack and keeps only the maps the runtime binds. The packs stay **outside** the
repository: the dev server maps `HOLLOW_WATCH_CC0_DIR` to `/cc0`, and the public preview
build carries none of them. With the directory absent the scene falls back to the step 1
flat greys and still runs.

| Role | Set | Asset ID | Source | Licence | Maps | Metres per tile | Used on |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| brick | Bricks 113 A | `Bricks113A` | [ambientCG](https://ambientcg.com/view?id=Bricks113A) | CC0 1.0 | ao, color, normal, roughness | 2.05 | Front and right facades |
| plaster | Concrete 034 | `Concrete034` | [ambientCG](https://ambientcg.com/view?id=Concrete034) | CC0 1.0 | color, normal, roughness | 2.6 | Left facade, room interiors, the alley return |
| clapboard | Planks 040 | `Planks040` | [ambientCG](https://ambientcg.com/view?id=Planks040) | CC0 1.0 | ao, color, normal, roughness | 1.6 | Opening reveals |
| cobblestone | Paving Stones 151 | `PavingStones151` | [ambientCG](https://ambientcg.com/view?id=PavingStones151) | CC0 1.0 | ao, color, normal, roughness | 2.4 | Street surface |
| slate | Ground 079 S | `Ground079S` | [ambientCG](https://ambientcg.com/view?id=Ground079S) | CC0 1.0 | ao, color, normal, roughness | 1.8 | Window sills and the facade string course |
| rusted_metal | Metal 064 | `Metal064` | [ambientCG](https://ambientcg.com/view?id=Metal064) | CC0 1.0 | color, normal, roughness | 1.2 | Reserved for fittings, not yet bound |

Two substitutions are worth flagging rather than hiding:

- The brief asks for **weathered plaster**; the search returned `Concrete034`, which is a
  rendered wall rather than lime plaster. Close enough for the greybox, wrong for final art.
- The brief asks for a **slate roof**; no roofing-tile pack offered a 1K JPG download, so
  `Ground079S`, a layered rock, stands in on the sills. There is no roof geometry yet.

Still missing against the brief's list: dirty window glass. The openings have no glazing
geometry, so there is nothing to put it on.

## Colour space and tiling

Colour maps are bound as sRGB; normal, roughness and occlusion are bound as linear data
(B8.1). `materials.mjs` builds UV0 by projecting each flat piece onto its own in-plane
basis **in metres**, so tiling is real-world and nothing stretches. The brick set at
2.05 m per 1024 px tile is about one texel per 2 mm, which is the density the fix note asked for.

Occlusion reads the second UV set in three.js, and this geometry has a single unwrap, so
`uv1` is set to the same attribute rather than left missing.

## Variation layer

A deterministic value noise over world position writes a per-vertex grey into the `color`
attribute, and the materials multiply albedo by it. That breaks the tile repeat across a
full facade without a second texture fetch. The noise is seeded by position alone, so the
same wall always varies the same way and screenshot comparisons stay stable.

## Not yet present

No lightmap. Baked light is deliberately excluded until the material pass is signed off;
when it lands it needs its own non-overlapping UV2 from Blender, and it must be verified by
viewing the lightmap alone on a flat white material before it is combined with anything.

## Concept art and layout

`concept-art/` and `layout/` come from the owner's brief pack and are not third-party
assets. Concept plates are mood reference only: they are never traced, never sampled into a
texture, and never used for framing, which `layout/hollow-watch-layout.json` owns.
