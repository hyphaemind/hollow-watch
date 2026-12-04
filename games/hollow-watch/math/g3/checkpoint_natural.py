"""Run natural Base simulation in restartable, fixed-size indexed chunks."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import fields
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

import model as m
import simulate as natural


def canonical(data) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def encode_stats(stats: natural.Stats) -> dict:
    return {item.name: list(value.items()) if isinstance(value, Counter) else value
            for item in fields(stats) for value in (getattr(stats, item.name),)}


def decode_stats(raw: dict, count: int) -> natural.Stats:
    stats = natural.Stats()
    if set(raw) != {item.name for item in fields(stats)}:
        raise ValueError('checkpoint stats fields mismatch')
    for item in fields(stats):
        key = item.name
        data = raw[key]
        if isinstance(getattr(stats, key), Counter):
            counter = Counter()
            for name, value in data:
                if key == 'holes' and isinstance(name, list):
                    name = tuple(name)
                if name in counter or type(value) is not int or value < 0:
                    raise ValueError('invalid checkpoint counter')
                counter[name] = value
            setattr(stats, key, counter)
        else:
            if type(data) is not int or data < 0:
                raise ValueError('invalid checkpoint integer')
            setattr(stats, key, data)
    if (stats.n != count or sum(stats.bins.values()) != count
            or stats.total != sum(stats.credit.values())
            or stats.total != sum(stats.symbols.values())
            or stats.total != sum(stats.multipliers.values())):
        raise ValueError('checkpoint counts do not reconcile')
    return stats


def atomic_write(path: Path, payload: bytes) -> None:
    with NamedTemporaryFile(dir=path.parent, prefix='.writing-', delete=False) as dest:
        temporary = Path(dest.name)
        try:
            dest.write(payload)
            dest.flush()
            os.fsync(dest.fileno())
            dest.close()
            temporary.replace(path)
        finally:
            dest.close()
            temporary.unlink(missing_ok=True)


def run(directory: Path, count: int, chunk: int, workers: int, seed: int, payload: bytes) -> dict:
    cfg = m.parse_config(payload)
    src = (Path(m.__file__).read_bytes(), Path(natural.__file__).read_bytes())
    identity = dict(seed=seed, config_sha256=sha256(payload).hexdigest(),
                    source_sha256=sha256(b'\0'.join(src)).hexdigest())
    contract = dict(identity, format=1, n=chunk)
    directory.mkdir(parents=True, exist_ok=True)
    merged = natural.Stats()
    existing = set()
    for path in sorted(directory.glob('chunk-*.json')):
        try:
            start = int(path.stem.removeprefix('chunk-'))
            if start < 0 or start % chunk or path.name != chunk_name(start):
                raise ValueError('checkpoint index mismatch')
            record = json.loads(path.read_bytes())
            if record['identity'] != dict(contract, start=start):
                raise ValueError('checkpoint identity mismatch')
            raw = record['stats']
            if sha256(canonical(raw)).hexdigest() != record['stats_sha256']:
                raise ValueError('checkpoint stats digest mismatch')
            stats = decode_stats(raw, chunk)
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f'{path.name}: {exc}') from exc
        if start < count:
            existing.add(start)
            merged.merge(stats)
    pending = [i for i in range(0, count, chunk) if i not in existing]
    print(f'Natural checkpoints: reused {len(existing)}; pending {len(pending)}', file=sys.stderr, flush=True)
    if pending:
        with ProcessPoolExecutor(max_workers=min(workers, len(pending))) as pool:
            tasks = {pool.submit(natural.simulate, seed, i, chunk, cfg): i for i in pending}
            for task in as_completed(tasks):
                i = tasks[task]
                stats = task.result()
                raw = encode_stats(stats)
                record = dict(identity=dict(contract, start=i), stats=raw,
                              stats_sha256=sha256(canonical(raw)).hexdigest())
                atomic_write(directory / chunk_name(i), canonical(record) + b'\n')
                merged.merge(stats)
                print(f'Natural checkpoint saved: start={i} n={chunk}', file=sys.stderr, flush=True)
    if merged.n != count:
        raise ValueError('checkpoint coverage is incomplete')
    return dict(merged.summary(), **identity, start=0, mode='base', config_version=cfg['version'])


def chunk_name(start: int) -> str:
    return f'chunk-{start:020d}.json'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=m.CONFIG)
    parser.add_argument('--directory', required=True, type=Path, help='Private checkpoint directory; one run at a time')
    parser.add_argument('--seed', required=True, type=int)
    parser.add_argument('--n', required=True, type=int)
    parser.add_argument('--chunk', type=int, default=250_000)
    parser.add_argument('--workers', type=int, default=1)
    args = parser.parse_args()
    if not (0 <= args.seed < 2**64 and 0 < args.chunk <= args.n <= 2**64 and not args.n % args.chunk
            and 1 <= args.workers <= 32):
        parser.error('invalid seed, count, chunk or workers; --n must be a positive multiple of --chunk')
    try:
        result = run(args.directory, args.n, args.chunk, args.workers, args.seed, args.config.read_bytes())
    except (OSError, ValueError) as err:
        parser.error(str(err))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
