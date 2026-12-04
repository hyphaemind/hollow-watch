# Custom book events

One `<type>.schema.json` (JSON Schema draft 2020-12) per custom event emitted by this title's math.
Register it in game.yaml under `events.custom: {<type>: events/<type>.schema.json}`.
`studio validate` checks every custom event in the published books against its schema.
