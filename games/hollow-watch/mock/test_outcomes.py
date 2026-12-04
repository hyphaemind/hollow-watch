"""Exercise each authored P1 case through the shared wallet HTTP handler."""
import json
import unittest
from urllib.error import HTTPError

from serve import CASEBOOK, PAYOUT_CAP, parse_casebook
from test_serve import STAKE, request, running_server

REQUIRED = frozenset("""
no_win small_win big_win two_scatter_tease
night_watch_0_elder night_watch_1_elder night_watch_2_elder night_watch_3_elder
night_watch_retrigger bullet_hole_cap boss_tier_1 boss_tier_2 boss_tier_3 boss_failed
descent_win descent_loss max_win disconnect_mid_round
""".split())


class RecordedOutcomesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = parse_casebook(json.loads(CASEBOOK.read_text(encoding="utf-8")))

    def test_required_cases_and_cap_fixture(self):
        self.assertEqual(set(self.cases), REQUIRED)
        self.assertEqual(self.cases["no_win"].book["payoutMultiplier"], 0)
        self.assertEqual(self.cases["max_win"].book["payoutMultiplier"], PAYOUT_CAP)

    def test_every_case_plays_replays_and_settles(self):
        with running_server(self.cases) as base:
            for name, mode in self.cases.items():
                with self.subTest(case=name):
                    def call(path, fields=None):
                        return request(base, path, fields, sid=f"test-{name}")

                    initial = call("/wallet/authenticate", {})["balance"]["amount"]
                    played = call("/wallet/play", {"amount": STAKE, "mode": name})
                    round_ = played["round"]
                    payout = STAKE * mode.book["payoutMultiplier"] // 100
                    self.assertEqual(played["balance"]["amount"], initial - STAKE)
                    self.assertEqual(round_["payout"], payout)
                    self.assertEqual(round_["state"], mode.book["events"])
                    replay = call(f"/bet/replay/hollow-watch/p1/{name}/1")
                    self.assertEqual(replay["state"], round_["state"])
                    self.assertEqual(replay["payoutMultiplier"], round_["payoutMultiplier"])
                    if name == "disconnect_mid_round":
                        self.assertTrue(round_["active"])
                        self.assertGreaterEqual(len(round_["state"]), 4)
                        for index in (1, len(round_["state"]) - 2):
                            cursor = str(index)
                            call("/bet/event", {"event": cursor})
                            self.assertEqual(call("/wallet/authenticate", {})["round"], round_ | {"event": cursor})
                        with self.assertRaises(HTTPError) as err:
                            call("/wallet/play", {"amount": STAKE, "mode": name})
                        self.assertEqual(err.exception.code, 400)
                    if round_["active"]:
                        settled = call("/wallet/end-round", {})["balance"]["amount"]
                    else:
                        settled = call("/wallet/balance", {})["balance"]["amount"]
                    self.assertEqual(settled, initial - STAKE + payout)
                    self.assertNotIn("round", call("/wallet/authenticate", {}))


if __name__ == "__main__":
    unittest.main()
