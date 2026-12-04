"""Math tests for this title. Run with `studio test hollow-watch` (each game runs in its own process)."""

from pathlib import Path

import pytest

from studio_math.testing import GameHarness

GAME = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def harness():
    return GameHarness(GAME)


def test_game_yaml_valid(harness):
    assert not harness.spec.errors, harness.spec.errors


def test_paytable_matches_yaml(harness):
    for sym in harness.spec.symbols:
        for kind, pay in (sym.get("pays") or {}).items():
            if harness.config.win_type in ("lines", "ways"):
                assert harness.config.paytable[(int(kind), sym["id"])] == pytest.approx(float(pay))


def test_reels_contain_only_declared_symbols(harness):
    ids = {s["id"] for s in harness.spec.symbols}
    for name, strips in harness.config.reels.items():
        assert len(strips) == harness.config.num_reels, name
        for strip in strips:
            assert set(strip) <= ids, (name, set(strip) - ids)


def test_rounds_are_deterministic_and_capped(harness):
    for mode in harness.spec.bet_modes:
        first = harness.play(mode, sim=7)
        second = harness.play(mode, sim=7)
        assert first == second
        assert first["payoutMultiplier"] <= harness.spec.bet_modes[mode].get("max_win", harness.spec.math["wincap"]) * 100


def test_books_follow_event_contract(harness):
    for mode in harness.spec.bet_modes:
        for sim in range(1, 40):
            book = harness.play(mode, sim=sim)
            types = [e["type"] for e in book["events"]]
            assert types[0] == "reveal"
            assert types[-1] == "finalWin"
            assert book["events"][-1]["amount"] == book["payoutMultiplier"]
            assert [e["index"] for e in book["events"]] == list(range(len(book["events"])))
