# Math

`hollow-watch/` is an SDK-shaped game folder (the Math SDK expects `games/<game_id>/`). The studio binds
the SDK's `PATH_TO_GAMES` to this `math/` folder, so the SDK reads `hollow-watch/reels/*.csv` and writes
`hollow-watch/library/` here, without copying or modifying the SDK.

- `game.yaml` (two levels up) defines symbols, paytable, board, reel recipes, bet modes, distributions,
  optimisation targets and simulation profiles.
- `reels/*.csv` are generated once (`studio math hollow-watch --generate-reels`) and then committed.
  Regenerating them changes the math and requires a math version bump.
- `library/` is build output (git-ignored): books, lookup tables, force files and `publish_files/`.

Commands:

    studio math hollow-watch --profile development
    studio math hollow-watch --profile production
