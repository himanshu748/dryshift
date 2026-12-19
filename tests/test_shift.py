"""Regression checks against the installed Monday replay and the planner in isolation."""

from datetime import date
import base64
import itertools
import json
import os
import re
from pathlib import Path
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from iris.planner import eligible, optimize


def get(path):
    base = "http://127.0.0.1:" + os.getenv("DRYSHIFT_PORT", "8094")
    with urlopen(base + "/api/" + path, timeout=15) as response:
        return json.load(response)


class Policy(unittest.TestCase):
    def test_exact_cutoff_and_zero_stock(self):
        day = date(2026, 12, 14)
        self.assertFalse(eligible(dict(qty=4, expiry="2027-01-04"), day))
        self.assertTrue(eligible(dict(qty=4, expiry="2027-01-05"), day))
        self.assertFalse(eligible(dict(qty=0, expiry="2027-01-05"), day))

    def test_both_constraints_against_exhaustive_search(self):
        candidates = [
            dict(id=i, slots=s, minutes=t, cents=v)
            for i, (s, t, v) in enumerate(
                [(4, 5, 11), (2, 7, 8), (3, 2, 8), (1, 6, 6), (2, 4, 4)]
            )
        ]
        subsets = [
            choice
            for n in range(len(candidates) + 1)
            for choice in itertools.combinations(candidates, n)
        ]
        for slots, minutes in itertools.product(range(9), range(16)):
            picked = optimize(candidates, slots, minutes)
            expected = max(
                sum(l["cents"] for l in choice)
                for choice in subsets
                if sum(l["slots"] for l in choice) <= slots
                and sum(l["minutes"] for l in choice) <= minutes
            )
            self.assertEqual(len(picked), len(set(picked)))
            self.assertEqual(sum(candidates[i]["cents"] for i in picked), expected)


class Monday(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = get("board")

    def test_cube_breakdown(self):
        suppliers = self.board["suppliers"]
        self.assertEqual(len(suppliers), 6)
        self.assertEqual(sum(s["due"] for s in suppliers), 1267)
        self.assertEqual(sum(s["met"] for s in suppliers), 1006)
        self.assertAlmostEqual(self.board["onTime"], 100600 / 1267)
        for supplier in suppliers:
            self.assertAlmostEqual(
                supplier["rate"], 100 * supplier["met"] / supplier["due"], delta=0.051
            )

    def test_plan_and_issue(self):
        weather = self.board["weather"]
        self.assertEqual(weather["mode"], "replay", "Select Monday replay first")
        self.assertEqual(weather["peak"], 93)
        replay = Path(__file__).parents[1] / "data/monday.json"
        self.assertEqual(weather["hours"], json.loads(replay.read_text())["hours"])
        self.assertEqual(weather["issue"], "DryShift-LOC-WARE-001")
        lots = self.board["lots"]
        self.assertEqual(len(lots), 119)
        self.assertEqual(len({l["bin"] for l in lots}), 119)
        chosen = [l for l in lots if l["id"] in self.board["selected"]]
        self.assertTrue(all(l["exposed"] and l["eligible"] for l in chosen))
        self.assertEqual(sum(l["slots"] for l in chosen), 20)
        self.assertEqual(sum(l["minutes"] for l in chosen), 54)
        self.assertEqual(sum(l["cents"] for l in chosen), 6620300)
        self.assertEqual(
            sum(l["cents"] for l in lots if l["id"] in self.board["baseline"]), 3838500
        )
        self.assertEqual(get("board?slots=0")["selected"], [])
        self.assertEqual(get("board?minutes=0")["selected"], [])
        smaller = get("board?slots=19")
        self.assertEqual(
            {lot["bin"] for lot in lots if lot["id"] in smaller["selected"]},
            {"A-08", "C-08", "C-14"},
        )

    def test_iris_pick_and_boundaries(self):
        self.assertEqual(get("lots/PART002?day=2026-12-11")["lot"]["qty"], 1560)
        self.assertEqual(get("lots/PART002")["lot"]["qty"], 880)
        self.assertIsNone(get("lots/PART002?day=2027-01-31")["lot"])
        self.assertIsNone(get("lots/PART999")["lot"])
        for path in ["lots/PART002?day=invalid", "board?minutes=-1", "board?slots=41"]:
            with self.assertRaises(HTTPError) as raised:
                get(path)
            self.assertEqual(raised.exception.code, 400)


class ReportStudio(unittest.TestCase):
    """DeepSeeWeb on the SCO web server ships Report Studio (Ideas Portal DPI-I-282)."""

    base = "http://127.0.0.1:" + os.getenv("DRYSHIFT_IRIS_PORT", "52794")

    def fetch(self, path, payload=None):
        key = (Path(__file__).parents[1] / ".env").read_text().strip().split("=", 1)[1]
        auth = base64.b64encode(("DryDesk:" + key).encode()).decode()
        req = Request(
            self.base + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Authorization": "Basic " + auth, "Content-Type": "application/json"},
        )
        with urlopen(req, timeout=20) as response:
            return response.read().decode()

    def test_studio_is_in_the_deployed_deepseeweb(self):
        index = self.fetch("/dsw/index.html")
        main = re.search(r"main-[A-Z0-9]+\.js", index).group(0)
        bundle = self.fetch("/dsw/" + main)
        self.assertIn("reportStudioHint", bundle)
        self.assertIn("report-studio", bundle)

    def test_dashboard_widgets_reach_deepseeweb(self):
        dash = json.loads(
            self.fetch(
                "/MDX2JSON/Dashboard?Namespace=SC",
                {"Dashboard": "DryShift/Monday.dashboard"},
            )
        )
        self.assertEqual(
            sorted(w["name"] for w in dash["widgets"]), ["DryDeliveries", "DryForecast"]
        )
