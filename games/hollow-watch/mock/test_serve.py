"""P1 runner contract. Test against a real loopback socket."""
from contextlib import contextmanager
import json
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from serve import create_server, parse_casebook

STAKE = 1_000_000
GRID = [["L1", "L2", "L3"], ["L2", "L3", "L4"], ["L3", "L4", "L1"],
        ["L4", "L1", "L2"], ["L1", "L2", "L3"]]


def casebook():
    return {"schemaVersion": 1, "cases": {
        name: {"description": name, "payoutMultiplier": payout, "events": [
            {"index": 0, "type": "reveal", "grid": GRID},
            {"index": 1, "type": "finalWin", "amount": payout},
        ]}
        for name, payout in (("no_win", 0), ("sample_win", 240))
    }}


@contextmanager
def running_server(cases):
    server = create_server(cases, port=0)
    with server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join(timeout=2)


def request(base, endpoint, fields=None, sid="p1-test"):
    body = None if fields is None else json.dumps({"sessionID": sid, **fields}).encode()
    req = Request(base + endpoint, data=body, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=5) as response:
        return json.load(response)


class MockRgsTests(unittest.TestCase):
    def test_wallet_resume_settle_and_replay_use_the_same_book(self):
        cases = parse_casebook(casebook())
        with running_server(cases) as base:
            auth = request(base, "/wallet/authenticate", {})
            initial = auth["balance"]["amount"]
            self.assertIn("sample_win", {m["mode"] for m in auth["config"]["gameModes"]})
            played = request(base, "/wallet/play", {"amount": STAKE, "mode": "sample_win"})
            self.assertTrue(played["round"]["active"])
            self.assertEqual(played["balance"]["amount"], initial - STAKE)
            self.assertEqual(request(base, "/bet/event", {"event": "0"}), {"event": "0"})
            recovered = request(base, "/wallet/authenticate", {})["round"]
            self.assertEqual(recovered, played["round"] | {"event": "0"})
            replay = request(base, "/bet/replay/hollow-watch/p1/sample_win/1")
            self.assertEqual(replay["state"], recovered["state"])
            self.assertEqual(replay["payoutMultiplier"], recovered["payoutMultiplier"])
            self.assertEqual(request(base, "/wallet/end-round", {})["balance"]["amount"],
                             initial - STAKE + recovered["payout"])
            self.assertNotIn("round", request(base, "/wallet/authenticate", {}))
            with self.assertRaises(HTTPError) as err:
                request(base, "/wallet/end-round", {})
            self.assertEqual(err.exception.code, 400)

    def test_zero_pay_round_is_closed_and_next_spin_works(self):
        with running_server(parse_casebook(casebook())) as base:
            initial = request(base, "/wallet/authenticate", {})["balance"]["amount"]
            for i in (1, 2):
                result = request(base, "/wallet/play", {"amount": STAKE, "mode": "no_win"})
                self.assertFalse(result["round"]["active"])
                self.assertEqual(result["balance"]["amount"], initial - i * STAKE)
            self.assertNotIn("round", request(base, "/wallet/authenticate", {}))

    def test_bad_payout_and_event_index_get_rejected_before_serving(self):
        for mutation in ({"index": 2}, {"amount": 239}, {"amount": False}):
            with self.subTest(mutation=mutation):
                raw = casebook()
                raw["cases"]["sample_win"]["events"][1].update(mutation)
                with self.assertRaisesRegex(ValueError, "sample_win"):
                    parse_casebook(raw)


if __name__ == "__main__":
    unittest.main()
