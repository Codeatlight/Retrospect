"""The app runs from app/retrospect.json alone; check that file and render every page."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
DATA = json.loads((APP / "retrospect.json").read_text(encoding="utf-8"))


def test_replay_hours_line_up():
    for period in ("dev", "final"):
        for campaign in DATA["campaigns"]:
            d = DATA["replay"][period][campaign]
            lengths = {k: len(v) for k, v in d.items() if isinstance(v, list)}
            assert len(set(lengths.values())) == 1, lengths
            assert d["hour"] == sorted(d["hour"])


def test_peek_traffic_is_in_time_order():
    # Hour 0 is the quietest only by chance; sorted counts would mean the hours were scrambled.
    n = DATA["peek"]["hourly_n"]
    assert len(n) == 168 and n != sorted(n)


def test_one_chosen_system_per_campaign():
    chosen = [r["campaign"] for r in DATA["final_policies"] if r["chosen"]]
    assert sorted(chosen) == sorted(DATA["campaigns"])


@pytest.mark.parametrize("page", ["home", "try", "replay", "ab", "groups", "system", "data"])
def test_page_renders(page):
    at = AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=60)
    at.session_state["page"] = page
    at.run()
    assert not at.exception, at.exception
