# Hollow Watch fix 05: distance, roofs, openings and night light

Owner brief, received 2026-11-29. Keep: the cobble pattern, the stone material, the side
walls receding correctly, and the wall lamps throwing light.

Fix the following, in order, and send a 16:9 and a 9:16 render after each step, with the
layout overlay on one of them.

## 1. Follow layout v2 (this is the main error)

- The current render is still the old layout: a 3x3 front block plus side walls, with the
  camera about 6 m from the doors. **Rebuild to `layout/hollow-watch-layout.json` version
  2**: 5 terraced houses on a curved street, one house per reel, all 15 openings on the
  house fronts, and the camera **20 m** from the house fronts (the JSON `houses[].center_m`
  gives the exact positions).
- The alley walls you built can stay as the **foreground street**: the side buildings run
  from behind the camera up to where the street opens onto the curved row of houses. They
  frame the shot. They carry no reel openings, only dark, unlit windows, a few closed
  shutters and one lamp each side.
- The street between the camera and the houses is 6 to 8 m wide (cobbles plus a 1.2 m
  sidewalk each side, with curbs).
- Run the camera-match marker test (fix-04, gate H1) before rendering anything else.

## 2. Roofs (currently black bands and missing textures)

- Real pitched roofs on every house: 40 to 50 degree pitch, slate or clay tile material
  (CC0), with a 0.3 to 0.5 m eave overhang, fascia boards, gutters and downpipes.
- Dormers for row r0 are real dormer boxes that stick out of the roof slope, each with its
  own small roof. They are not holes in a gable.
- Add brick chimneys with pots, and vary the ridge heights by 0.3 to 0.8 m between houses.
  Ridges sag slightly.
- The black stripes and zigzags in the current gables are missing geometry or broken UVs.
  Fix them: no surface may render black without a reason.
- Above the roofs, show background rooftops and chimneys fading into fog, then the sky.

## 3. Openings (currently flat glowing boxes)

- Each opening has a stone or timber frame, a sill or step, wall thickness of at least
  0.4 m, and glass panes with mullions (some broken).
- Doors are real doors: a frame, a lintel, 1 or 2 steps, and a door leaf (live object
  later, per fix-04).
- The room behind each opening has a back wall, one or two furniture silhouettes and a
  visible lamp. The room is dark except for a pool of lamp light. It must not glow
  uniformly like a light box.
- Lamp intensity is far lower: in the `lamp_*` passes, the brightest pixel of a lit room
  should sit around 1.5 to 3 times the facade's mid-tone, not at pure white.

## 4. Material variety and wear

- Use different materials per house (brick, timber frame with plaster, painted plank,
  stone, tarred wood), not the same beige stone everywhere.
- Add grime at the base of the walls, rain streaks under the sills, salt stains, and moss
  near the ground. Leave the rusty pipes on at most 1 in 3 facades, and fix the black dash
  artifacts on the walls and pipes.
- Texel density: stone blocks 30 to 60 cm, bricks 21.5 x 6.5 cm. Check the scale against
  the 1.80 m hero.

## 5. Night lighting (currently looks like evening interior light)

- Cut the overall exposure. The main light is a cool moon key from back-right, high, with
  soft shadows. The warm light comes only from lamps and windows, in pools.
- The ground is wet: low roughness with puddles, reflecting windows and lamps. It is not
  evenly lit.
- Add fog that thickens with distance, so the far houses are slightly hazed.
- Replace the flat navy sky with a gradient, cloud bands, a moon glow back-right and a
  light haze over the roofline.
- Grayscale check: the lit openings are the brightest areas, the facades are mid-dark, and
  the foreground street and hero area are the darkest.

## Report

Renders per step, the check-layout and marker test output, and the material list with CC0
sources in `docs/ASSETS.md`.
