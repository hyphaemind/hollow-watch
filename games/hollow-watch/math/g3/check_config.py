"""Validate candidate shape and exact integer-weight invariants before long simulations."""
import argparse
from collections.abc import Iterator
from hashlib import sha256
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

SCHEMA = Path(__file__).with_name('candidate.schema.json')
MAX_DRAW = 2**32


def object_without_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'duplicate JSON property: {key}')
        obj[key] = value
    return obj


def decimal_paths(value, path='') -> Iterator[str]:
    if isinstance(value, float):
        yield path
    elif isinstance(value, (list, dict)):
        for k, v in value.items() if isinstance(value, dict) else enumerate(value):
            yield from decimal_paths(v, f'{path}.{k}' if path else str(k))


def rule_issues(cfg) -> Iterator[str]:
    limit = cfg['proposal_denominator']
    tables = [(key, cfg['quickdraw'][key.removeprefix('quickdraw.')])
              for key in ('quickdraw.attempt', 'quickdraw.count', 'quickdraw.replace')]
    tables.extend((('z2', cfg['z2']), ('boss_hunt.firing', cfg['boss_hunt']['firing'])))
    for mode in ('base', 'night'):
        for symbol, weight in cfg[mode]['proposals'].items():
            if weight > limit:
                yield f'{mode}.proposals.{symbol}: exceeds proposal_denominator'
        tables.extend((f'{mode}.{key}', cfg[mode][key]) for key in ('lantern', 'fill'))
    if cfg['night']['proposals']['Z4']:
        yield 'night.proposals.Z4: Descent sigils are not allowed during Night Watch'
    if not sum(w for symbol, w in cfg['base']['fill'] if symbol != 'W'):
        yield 'base.fill: reel 1 renormalization has no positive weight'
    if not sum(w for symbol, w in cfg['night']['fill'] if symbol != 'W'):
        yield 'night.fill: reel 1 renormalization has no positive weight'
    for name, table in tables:
        if len({key for key, _ in table}) != len(table):
            yield f'{name}: duplicate draw category'
        if not 1 <= sum(w for _, w in table) <= MAX_DRAW:
            yield f'{name}: total weight must be in [1, 2**32]'
    for i, (ammo, _, relic, _, lurker, bullet) in enumerate(cfg['descent']):
        if not 1 <= ammo + relic + lurker + bullet <= MAX_DRAW:
            yield f'descent.{i}: total weight must be in [1, 2**32]'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', metavar='CONFIG', type=Path, nargs='+')
    args = parser.parse_args()
    schema = json.loads(SCHEMA.read_bytes())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    failed = False
    for path in args.paths:
        try:
            payload = path.read_bytes()
            cfg = json.loads(payload, object_pairs_hook=object_without_duplicates)
            schema_issues = [f'{".".join(map(str, err.absolute_path)) or "<root>"}: {err.message}'
                             for err in validator.iter_errors(cfg)]
            issues = schema_issues or [f'{p}: use an integer JSON token, not a decimal or non-finite number'
                                       for p in decimal_paths(cfg)] or list(rule_issues(cfg))
        except (OSError, ValueError) as err:
            issues = [str(err)]
        if issues:
            failed = True
            for issue in issues:
                print(f'{path.name}: {issue}', file=sys.stderr)
        else:
            print(f'{path.name}: valid | SHA-256 {sha256(payload).hexdigest()}')
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
