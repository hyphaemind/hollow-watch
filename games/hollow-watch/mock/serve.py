"""Hollow Watch P1: deterministic recorded cases on the studio's loopback wallet."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import random
import re
from threading import Lock

from studio_rgs_mock.server import API, MockState, make_handler

CASEBOOK = Path(__file__).with_name("outcomes.json")
CASE_SLUG = re.compile(r"[a-z][a-z0-9_]*")
LOCAL_ORIGIN = re.compile(r"^https?://(?:localhost|127\.0\.0\.1)(?::[0-9]{1,5})?$")
PAYOUT_CAP = 10_000 * 100  # Stored payout is in hundredths of base stake.


@dataclass(frozen=True)
class CaseMode:
    name: str
    book: dict
    cost: float = 1.0

    def draw(self, _rng: random.Random) -> dict:
        return self.book

    def by_event_id(self, event_id: int) -> dict | None:
        return self.book if event_id == self.book["id"] else None


def parse_casebook(raw: object) -> dict[str, CaseMode]:
    if not isinstance(raw, dict) or type(raw.get("schemaVersion")) is not int or raw["schemaVersion"] != 1:
        raise ValueError("expected P1 casebook schemaVersion 1")
    cases = raw.get("cases")
    if not isinstance(cases, dict) or not cases:
        raise ValueError("expected a non-empty cases object")
    modes = {}
    for name, book in cases.items():
        if not CASE_SLUG.fullmatch(name) or not isinstance(book, dict):
            raise ValueError(f"{name}: invalid case slug or case object")
        description = book.get("description")
        payout, events = book.get("payoutMultiplier"), book.get("events")
        if not isinstance(description, str) or not description.strip():
            raise ValueError(f"{name}: missing case description")
        if type(payout) is not int or not 0 <= payout <= PAYOUT_CAP:
            raise ValueError(f"{name}: invalid payoutMultiplier")
        if not isinstance(events, list) or len(events) < 2:
            raise ValueError(f"{name}: expected reveal and finalWin events")
        for i, event in enumerate(events):
            if (not isinstance(event, dict) or type(event.get("index")) is not int or event["index"] != i
                    or not isinstance(event.get("type"), str) or not event["type"].strip()):
                raise ValueError(f"{name}: invalid event at index {i}")
        first, last = events[0], events[-1]
        grid = first.get("grid")
        if (first["type"] != "reveal" or not isinstance(grid, list) or len(grid) != 5
                or not all(isinstance(col, list) and len(col) == 3 for col in grid)):
            raise ValueError(f"{name}: first event must reveal a 5 x 3 grid")
        if last["type"] != "finalWin" or type(last.get("amount")) is not int or last["amount"] != payout:
            raise ValueError(f"{name}: finalWin must match payoutMultiplier")
        modes[name] = CaseMode(name, {"id": 1, "events": events, "payoutMultiplier": payout})
    return modes


class CaseState(MockState):
    def __init__(self, cases: dict[str, CaseMode]):
        self.game_id = "hollow-watch"
        self.modes = cases
        self.start_balance = 1_000 * API
        self.sessions = {}
        self.rng = random.Random(0)  # Required by the shared wallet handler; CaseMode ignores it.
        self.lock = Lock()


def create_server(cases: dict[str, CaseMode], port: int) -> ThreadingHTTPServer:
    shared_handler = make_handler(CaseState(cases), LOCAL_ORIGIN)

    class Handler(shared_handler):
        def do_GET(self):
            if not self.path.startswith("/bet/replay/hollow-watch/p1/"):
                return self._send(404, None)
            return super().do_GET()

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    try:
        cases = parse_casebook(json.loads(CASEBOOK.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    with create_server(cases, args.port) as server:
        print(f"Hollow Watch P1 mock: http://127.0.0.1:{server.server_port} ({len(cases)} deterministic cases)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
