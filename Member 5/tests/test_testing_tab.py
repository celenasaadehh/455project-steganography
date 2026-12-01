"""Automated tests for the Testing tab (member5.py and live_runner.py).

The tab is plugged into the website by Member 3's app.py. Here it is tested on its own,
in a small Flask app, so these tests never start the real website or touch its database.

Run from the "Member 5" folder:
    python -m unittest tests.test_testing_tab -v
"""
from __future__ import annotations

import csv
import importlib.util
import sys
import time
import unittest
import zlib
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import common  # noqa: E402  (puts Member 1 and Member 2 on the path)

try:
    import flask
except ImportError:  # pragma: no cover
    raise unittest.SkipTest("Flask is not installed")

import live_runner  # noqa: E402
import member5  # noqa: E402


def gallery_ready() -> bool:
    return (member5.GALLERY / "01-ocean.png").exists()


class TabTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = flask.Flask(__name__)
        app.config.update(SECRET_KEY="testing-tab", TESTING=True)
        member5.init_app(app)
        cls.app = app

    def signed_in(self):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["uid"] = 1
        return client


class TestListTests(TabTestCase):
    def test_tab_lists_every_test_that_unittest_runs(self):
        listed = member5.suites()
        discovered = unittest.defaultTestLoader.discover(str(member5.TESTS), top_level_dir=str(member5.TESTS))
        if any(type(test).__module__ == "unittest.loader" for test in live_runner.flatten(discovered)):
            self.skipTest("some test files cannot be loaded with this Python (install Member 5's requirements)")
        self.assertEqual(listed["total"], discovered.countTestCases())
        self.assertEqual(listed["total"], sum(f["count"] for f in listed["files"]))
        self.assertIn("test_testing_tab", [f["file"] for f in listed["files"]])
        for group in listed["files"]:                    # every group gets a name on the choice bar and a summary
            with self.subTest(file=group["file"]):
                self.assertNotEqual(group["short"], group["file"])
                self.assertTrue(group["summary"])

    def test_every_test_file_is_a_level_with_bullets_and_a_diagram(self):
        listed = member5.suites()
        worlds = [w["id"] for w in listed["worlds"]]
        self.assertEqual({level["file"] for level in member5.LEVELS}, {path.stem for path in member5._test_files()})
        self.assertEqual([f["file"] for f in listed["files"]], [level["file"] for level in member5.LEVELS])
        for group in listed["files"]:                    # a new test file needs its level in member5.LEVELS
            with self.subTest(file=group["file"]):
                self.assertIn(group["world"], worlds)
                self.assertEqual(len(group["bullets"]), 3)
                self.assertTrue(3 <= len(group["flow"]) <= 5)
        # The worlds come one after another: does it work, can it be broken, can it be fixed.
        order = [worlds.index(f["world"]) for f in listed["files"]]
        self.assertEqual(order, sorted(order))

    def test_source_shows_the_real_code_of_a_test(self):
        code = member5.test_source("test_birthday_attack", "TheoryTests", "test_classic_birthday_paradox")
        self.assertTrue(code.startswith("def test_classic_birthday_paradox"))
        self.assertIn("collision_probability(23, 365)", code)

    def test_source_refuses_anything_that_is_not_a_test(self):
        probes = (
            ("../../Member 4/tests/test_member4", "HistoryApi", "test_requires_login"),  # a real test outside tests/
            ("test_testing_tab", "TabTestCase", "signed_in"),            # real code that is not a test
            ("test_testing_tab", "TabTestCase", "setUpClass"),
            ("test_birthday_attack", "NoSuchClass", "test_classic_birthday_paradox"),
            ("../member5", "x", "test_x"), ("", "", ""),
        )
        for file, cls, test in probes:
            with self.subTest(file=file, test=test):
                self.assertIsNone(member5.test_source(file, cls, test))
        client = self.signed_in()
        for query in ("file=../../Member 4/tests/test_member4&cls=HistoryApi&test=test_requires_login",
                      "file=test_testing_tab&cls=TabTestCase&test=signed_in"):
            with self.subTest(query=query):
                self.assertEqual(client.get(f"/api/testing/source?{query}").status_code, 404)


class TestLiveRun(TabTestCase):
    def test_a_failing_set_up_marks_every_test_it_holds(self):
        class Broken(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                raise RuntimeError("set-up broke")

            def test_a(self):
                pass

            def test_b(self):
                pass
        Broken.__qualname__ = "Broken"
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Broken)
        plan = [live_runner.describe(test) for test in live_runner.flatten(suite)]
        events = []
        with mock.patch.object(live_runner, "emit", lambda **event: events.append(event)):
            result = live_runner.LiveResult(plan)
            suite.run(result)
        self.assertEqual(sorted(e["test"] for e in events), ["test_a", "test_b"])
        self.assertTrue(all(e["status"] == "error" and "set-up broke" in e["detail"] for e in events))
        self.assertEqual(result.counts["error"], 2)

    def test_a_file_that_cannot_be_loaded_is_named_after_the_file(self):
        missing = unittest.defaultTestLoader.loadTestsFromName("test_no_such_module_here")
        broken = next(live_runner.flatten(missing))
        self.assertEqual(live_runner.describe(broken)["file"], "test_no_such_module_here")
        self.assertEqual(live_runner.setup_target("setUpClass (tests.test_integration.WebsiteTests)"),
                         ("setUpClass", "test_integration", "WebsiteTests"))

    def test_live_run_reports_every_test_of_a_file(self):
        client = self.signed_in()
        started = client.post("/api/testing/run", data={"file": "test_birthday_attack"})
        self.assertEqual(started.status_code, 200, started.get_json())
        run, events, since = started.get_json()["run"], [], 0
        deadline = time.time() + 60
        while time.time() < deadline:
            reply = client.get(f"/api/testing/run/{run}?since={since}").get_json()
            events += reply["events"]
            since = reply["next"]
            if reply["done"]:
                break
            time.sleep(0.2)
        plan = [e for e in events if e["type"] == "plan"]
        results = [e for e in events if e["type"] == "test"]
        done = [e for e in events if e["type"] == "done"]
        self.assertEqual(len(plan), 1)
        self.assertEqual(len(plan[0]["tests"]), 8)
        self.assertEqual(len(results), 8)
        self.assertTrue(all(e["status"] == "pass" and e["file"] == "test_birthday_attack" for e in results))
        self.assertEqual(done[0]["total"], 8)
        self.assertEqual(done[0]["pass"], 8)

    def test_the_levels_run_in_their_own_order(self):
        suite = unittest.defaultTestLoader.discover(str(member5.TESTS), pattern="test_[bh]*.py", top_level_dir=str(member5.TESTS))
        before = [live_runner.describe(test)["file"] for test in live_runner.flatten(suite)]
        ordered = live_runner.in_order(suite, ["test_hardening", "test_birthday_attack"])
        after = [live_runner.describe(test)["file"] for test in live_runner.flatten(ordered)]
        self.assertEqual((before[0], before[-1]), ("test_birthday_attack", "test_hardening"))   # alphabetical
        self.assertEqual((after[0], after[-1]), ("test_hardening", "test_birthday_attack"))     # as asked
        self.assertEqual(sorted(after), sorted(before))                                          # the same tests

    def test_run_refuses_an_unknown_file(self):
        for name in ("no_such_file", "../member5", "test_birthday_attack.py"):
            with self.subTest(name=name):
                self.assertEqual(self.signed_in().post("/api/testing/run", data={"file": name}).status_code, 400)

    def test_unknown_run_is_reported_clearly(self):
        self.assertEqual(self.signed_in().get("/api/testing/run/nothing").status_code, 404)


class TestDemos(TabTestCase):
    def test_damage_demo_never_returns_a_wrong_message(self):
        carriers = ["text"] + (["image"] if gallery_ready() else [])
        for carrier in carriers:
            for password in (None, "demo pass"):
                with self.subTest(carrier=carrier, password=password):
                    steps = member5.damage_demo(carrier, "Meet me at the library at 5pm", password)["steps"]
                    damages = [s for s in steps if s["kind"] == "damage"]
                    self.assertEqual(len(damages), 8)
                    self.assertTrue(all(s["outcome"] in ("same", "rejected") for s in damages))
                    self.assertEqual([s["outcome"] for s in damages[:2]], ["same", "same"])
                    self.assertGreaterEqual(sum(s["outcome"] == "rejected" for s in damages), 4)
                    self.assertEqual(steps[-1]["outcome"], "same")

    def test_damage_demo_refuses_an_empty_or_long_message(self):
        for message in ("", "x" * 501):
            with self.subTest(length=len(message)), self.assertRaises(ValueError):
                member5.damage_demo("text", message, None)
        self.assertEqual(self.signed_in().post("/api/testing/demo/damage", data={"message": ""}).status_code, 400)

    def test_birthday_demo_swaps_without_a_password_and_fails_with_one(self):
        if not gallery_ready():
            self.skipTest("Member 3's gallery pictures are not in the repository")
        result = member5.birthday_demo()
        found = next(s for s in result["steps"] if s["kind"] == "found")
        harmless, harmful = [line.strip('"') for line in found["detail"].splitlines()[:2]]
        self.assertNotEqual(harmless, harmful)
        self.assertEqual(len(harmless), len(harmful))
        self.assertEqual(zlib.crc32(harmless.encode()), zlib.crc32(harmful.encode()))
        self.assertEqual(f"{zlib.crc32(harmless.encode()):08x}", result["crc32"])
        attacks = [s["outcome"] for s in result["steps"] if s["kind"] == "attack"]
        defence = [s["outcome"] for s in result["steps"] if s["kind"] == "defence"]
        self.assertEqual(attacks, ["accepted", "accepted"])
        self.assertEqual(defence, ["rejected"])


class TestResults(TabTestCase):
    @staticmethod
    def table(name):
        with (member5.RESULTS / f"{name}.csv").open(encoding="utf-8") as handle:
            return list(csv.DictReader(handle))

    def test_headline_numbers_come_from_the_result_tables(self):
        values = [n["value"] for n in member5.results()["numbers"]]
        capacity = next(r for r in self.table("image_capacity") if r["image_size"].startswith("960 x 720"))
        full = [r for r in self.table("image_distortion_summary") if r["payload_percent_of_capacity"] == "100"]
        team_psnr = next(float(r["mean_psnr_db"]) for r in full if r["method"].startswith("texture"))
        caught = [float(r["caught_at_5_percent_false_alarms"]) for r in self.table("detect_photos")
                  if r["bits_per_colour_value"] == "0.2" and r["detector"] != "Chi-square" and r["method"] == "Team's method"]
        hardening = [r for r in self.table("hardening_detection")
                     if r["bits_per_colour_value"] == "0.2" and r["detector"] in ("RS analysis", "SPA", "WS")]
        flips = max(float(r["auc"]) for r in hardening if r["method"] == "Team's method (flips)")
        safe = max(float(r["auc"]) for r in hardening if r["method"] == "Safe ±1")
        formats = [r for r in self.table("detect_format") if r["pictures"].startswith("team's method")]
        header = f"{sum(int(r['flagged']) for r in formats)} / {sum(int(r['count']) for r in formats)}"
        small = {r["hiding_mode"]: float(r["caught_at_5_percent_false_alarms"]) for r in self.table("jpeg_png_comparison")
                 if r["message"] == "10 bytes"}
        jpeg = f"{next(v for k, v in small.items() if k.startswith('JPEG')):.0%} vs {next(v for k, v in small.items() if 'flips' in k):.0%}"
        tries = next(float(r["measured_mean_tries"]) for r in self.table("birthday_digest_sizes") if r["check_value_bits"] == "32")
        swap = self.table("birthday_attack_on_project")[0]["text_swap_accepted"] == "True"
        self.assertEqual(values, [f"{int(capacity['capacity_bytes']):,} B", f"{team_psnr:.1f} dB",
                                  f"{min(caught):.0%}–{max(caught):.0%}", header, f"{flips:.2f} → {safe:.2f}", jpeg, f"{tries:,.0f}",
                                  "Accepted" if swap else "Rejected"])
        reply = self.signed_in().get("/api/testing/results").get_json()
        self.assertEqual([n["value"] for n in reply["numbers"]], values)

    def test_fix_numbers_come_from_the_hardening_tables(self):
        fix = member5.results()["hardening"]
        rows = [r for r in self.table("hardening_detection") if r["bits_per_colour_value"] == "0.2"]
        for shown, name in zip(fix["detectors"], ("RS analysis", "SPA", "WS")):
            with self.subTest(detector=name):
                flips = next(float(r["auc"]) for r in rows if r["detector"] == name and r["method"] == "Team's method (flips)")
                safe = next(float(r["auc"]) for r in rows if r["detector"] == name and r["method"] == "Safe ±1")
                self.assertEqual((shown["flips"], shown["safe"]), (flips, safe))
        works = next(r for r in self.table("hardening_works") if r["bits_per_colour_value"] == "0.2")
        self.assertEqual((fix["pictures"], fix["refused_safe"], fix["refused_simple"]),
                         (int(works["pictures"]), int(works["refused_safe_plus_minus"]), int(works["refused_simple_plus_minus"])))
        self.assertEqual(len(fix["detectors"]), 3)

    def test_chart_route_serves_only_the_listed_charts(self):
        client = self.signed_in()
        chart = member5.results()["charts"][0]["file"]
        response = client.get(f"/member5/results/{chart}")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data.startswith(b"\x89PNG"))
        response.close()
        for name in ("image_capacity.csv", "..%2Fmember5.py", "birthday_attack_log.txt", "nothing.png"):
            with self.subTest(name=name):
                self.assertEqual(client.get(f"/member5/results/{name}").status_code, 404)

    def test_everything_needs_sign_in_except_the_tab_files(self):
        visitor = self.app.test_client()
        for url in ("/api/testing/suites", "/api/testing/results", "/api/testing/source?file=x",
                    "/api/testing/run/x", f"/member5/results/{member5.CHARTS[0][0]}"):
            with self.subTest(url=url):
                self.assertEqual(visitor.get(url).status_code, 401)
        for url in ("/api/testing/run", "/api/testing/demo/damage", "/api/testing/demo/birthday"):
            with self.subTest(url=url):
                self.assertEqual(visitor.post(url).status_code, 401)
        script = visitor.get("/member5/static/member5.js")
        self.assertEqual(script.status_code, 200)
        script.close()


if __name__ == "__main__":
    unittest.main()
