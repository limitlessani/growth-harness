import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from harness import changelog, dashboard, grid
from tests.helpers import ROOT, entry


def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "growth.py"), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.example = self.tmp / "example"
        shutil.copytree(ROOT / "example", self.example)

    def test_blank_change_is_refused_with_an_error_code(self):
        before = (self.example / "changes.json").read_bytes()
        result = run("add", self.example, ROOT / "starter" / "change.json")
        self.assertEqual(result.returncode, 1)
        for field in ("expected", "check_on", "approved_by"):
            self.assertIn(field, result.stderr)
        self.assertEqual((self.example / "changes.json").read_bytes(), before)

    def test_new_company_goes_through_the_loop(self):
        mine = self.tmp / "mine"
        self.assertEqual(run("new", mine).returncode, 0)
        self.assertNotEqual(run("new", mine).returncode, 0, "must not overwrite a folder")
        company = json.loads((mine / "company.json").read_text())
        change = self.tmp / "change.json"
        change.write_text(json.dumps(entry(approved_by=company["approvers"][0])))
        self.assertEqual(run("add", mine, change).returncode, 0)
        due = run("due", mine, "--today", "2031-05-15")
        self.assertIn("Move the poster to the door", due.stdout)
        closed = run("close", mine, "2031-05-01-move-the-poster-to-the-door", "--today", "2031-05-15",
                     "--actual", "9", "--decision", "stop", "--learned", "No", "--by", company["approvers"][0])
        self.assertEqual(closed.returncode, 0, closed.stderr)
        self.assertIn("Nothing is due", run("due", mine, "--today", "2031-05-15").stdout)
        self.assertEqual(run("log", mine).returncode, 0)
        self.assertEqual(run("dash", mine, "--today", "2031-05-15").returncode, 1, "there is no snapshot yet")
        week = json.loads((ROOT / "starter" / "snapshot.json").read_text())
        week["week_ending"] = "2031-05-11"
        for key in ("spend", "visits", "first_orders", "repeat_orders"):
            week["channels"][0][key] = 0
        (mine / "snapshots" / "2031-05-11.json").write_text(json.dumps(week))
        dash = run("dash", mine, "--today", "2031-05-15")
        self.assertEqual(dash.returncode, 0, dash.stderr)
        self.assertTrue((mine / "dashboard.html").exists())

    def test_grid_command_fails_on_a_grid_that_is_not_ready(self):
        blank = ROOT / ".claude/skills/campaign-round/templates/grid.md"
        self.assertEqual(run("grid", blank).returncode, 1)

    def test_a_file_it_cannot_read_gives_a_message_not_a_crash(self):
        photo = self.tmp / "photo.txt"
        photo.write_bytes(b"\xff\xfe\x00\x89")
        for args in (("copy", self.example, photo), ("grid", photo), ("add", self.example, photo),
                     ("add", self.example, self.tmp)):
            with self.subTest(args[0]):
                result = run(*args)
                self.assertEqual(result.returncode, 1)
                self.assertNotIn("Traceback", result.stderr)

    def test_copy_command_fails_on_a_banned_word(self):
        ad = self.tmp / "ad.txt"
        ad.write_text("Artisan bread")
        self.assertEqual(run("copy", self.example, ad).returncode, 1)
        ad.write_text("Bread")
        self.assertEqual(run("copy", self.example, ad).returncode, 0)


class TheExample(unittest.TestCase):
    folder = ROOT / "example"

    def test_checked_in_pages_match_the_data(self):
        self.assertEqual((self.folder / "changes.md").read_text(encoding="utf-8"), changelog.render(self.folder))
        self.assertEqual((self.folder / "dashboard.html").read_text(encoding="utf-8"),
                         dashboard.build(self.folder))

    def test_grid_and_ads_pass_their_checks(self):
        campaign = next(self.folder.glob("rounds/*/grid.md")).parent
        self.assertEqual(grid.check(campaign / "grid.md"), [])
        result = run("copy", self.folder, campaign / "build")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_has_a_stopped_change_and_one_due(self):
        entries = changelog.load(self.folder)
        self.assertIn("stop", [e.get("decision") for e in entries])
        self.assertTrue(changelog.due(entries, "2031-04-07"))

    def test_launch_entry_in_the_handoff_is_the_one_in_the_log(self):
        launch = json.loads(next(self.folder.glob("rounds/*/launch-change.json")).read_text(encoding="utf-8"))
        logged = {e["what"]: e for e in changelog.load(self.folder)}[launch["what"]]
        for field, value in launch.items():
            self.assertEqual(logged[field], value)
