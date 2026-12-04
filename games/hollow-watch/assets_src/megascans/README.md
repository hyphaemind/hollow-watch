# Megascans source files (not in this repository)

The Blender harbor scenes and the optional local art review use six Quixel Megascans items (about 81 MB of zips,
glTF and 2K textures). They are licensed third-party content, so they are not committed here.

`megascans-inventory.json` lists every item: name, Fab/Quixel asset id in the zip name, archive size, meshes,
texture maps and resolutions.

To restore them:
1. Download each item from Fab (search by the asset id in the zip name, for example `sbeuj` for Street Cobblestone)
   at the "Mid" quality, glTF format (the decal uses the 2K UE pack), into `assets_src/megascans/_zips/`.
2. Run `python games/hollow-watch/tools/unpack-megascans.py` from the repository root; it unpacks the zips into
   `assets_src/megascans/<item>/` and rewrites the inventory.
3. For browser art review, point `HOLLOW_WATCH_CC0_DIR` / `HOLLOW_WATCH_HARBOR_DIR` at the exported folders
   (see the root README). The playable build never needs them.

The owner's original copy is on the studio machine at `stake-slot-studio/games/hollow-watch/assets_src/megascans/`.
