"""Game-specific book events.

Every custom event needs: a JSON schema in events/<type>.schema.json, an entry in game.yaml
(events.custom), a TypeScript type + handler in frontend/src/game, a Storybook story and a fixture.
Keep "index" and "type" as the first two keys, like the SDK events.
"""
