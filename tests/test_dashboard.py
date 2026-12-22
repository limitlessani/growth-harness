from harness import changelog, dashboard
from harness.company import Refused
from tests.helpers import FolderTest, entry


def week(day, **row):
    base = {"name": "Posters", "spend": 50, "visits": 200, "orders": 10, "repeats": 4}
    base.update(row)
    return {"week_ending": day, "channels": [base]}


class Dashboard(FolderTest):
    def setUp(self):
        super().setUp()
        self.write("snapshots/2031-05-11.json", week("2031-05-11", orders=8))
        self.write("snapshots/2031-05-18.json", week("2031-05-18"))

    def build(self, today="2031-05-19"):
        return dashboard.build(self.folder, today)

    def test_shows_funnel_channels_changes_due_and_lessons(self):
        done = changelog.add(self.folder, entry(what="Red poster"))
        changelog.close(self.folder, done["id"], today="2031-05-15", actual="9 a week",
                        decision="stop", learned="Red was ignored", decided_by="Ida")
        changelog.add(self.folder, entry(what="Door poster", check_on="2031-05-18"))
        page = self.build()
        for text in ("Visits", "Repeat orders", "Posters", "Door poster", "1 day late", "Red was ignored", "9 a week"):
            self.assertIn(text, page)

    def test_uses_the_newest_week_and_works_out_cost(self):
        page = self.build()
        self.assertIn("2031-05-18", page)
        self.assertIn("$5.00", page)
        self.assertIn("Spend per order<", page)

    def test_no_orders_does_not_break_the_cost(self):
        self.write("snapshots/2031-05-18.json", week("2031-05-18", orders=0, repeats=0, visits=0))
        self.assertIn("none yet", self.build())

    def test_text_from_files_cannot_become_html(self):
        changelog.add(self.folder, entry(what="<script>alert(1)</script>"))
        self.assertNotIn("<script>alert", self.build())

    def test_no_name_or_note_can_become_html(self):
        bad = "<script>alert(1)</script>"
        about = self.read("company.json")
        self.write("company.json", dict(about, name=bad, what=bad, currency=bad, approvers=[bad],
                                        funnel=[dict(step, label=bad) for step in about["funnel"]]))
        self.write("channels.json", [{"name": bad, "stage": bad, "next": bad}])
        for day in ("2031-05-11", "2031-05-18"):
            self.write(f"snapshots/{day}.json", week(day, name=bad))
        text = dict(area=bad, what=bad, why=bad, expected=bad, approved_by=bad)
        changelog.add(self.folder, entry(id="a", **text))
        changelog.add(self.folder, entry(id="b", **text))
        changelog.close(self.folder, "b", today="2031-05-15", actual=bad, decision="keep", learned=bad, decided_by=bad)
        self.assertNotIn("<script", self.build())

    def test_files_in_the_wrong_shape_are_refused(self):
        good = {name: self.read(name) for name in ("company.json", "channels.json")}
        good["snapshots/2031-05-18.json"] = week("2031-05-18")
        about = good["company.json"]
        for name, bad in (
            ("company.json", []), ("company.json", dict(about, funnel=["a", "b"])),
            ("company.json", dict(about, funnel=[{"key": "a"}, {"key": "b"}])), ("company.json", dict(about, name=5)),
            ("channels.json", {}), ("channels.json", ["Posters"]), ("channels.json", [{"stage": "x"}]),
            ("channels.json", [{"name": "Posters", "next": 5}]), ("channels.json", good["channels.json"] * 2),
            ("snapshots/2031-05-18.json", []), ("snapshots/2031-05-18.json", {"week_ending": "2031-05-18", "channels": "x"}),
            ("snapshots/2031-05-18.json", week("2031-05-18", name=["x"])),
            ("snapshots/2031-05-18.json", week("2031-05-18", spend=float("inf"))),
            ("snapshots/2031-05-18.json", week("2031-05-25")),
        ):
            with self.subTest(name=name, bad=bad), self.assertRaises(Refused):
                self.write(name, bad)
                self.build()
            self.write(name, good[name])

    def test_a_week_that_has_not_ended_is_refused(self):
        self.build(today="2031-05-18")
        with self.assertRaises(Refused):
            self.build(today="2031-05-17")

    def test_a_missing_week_is_not_called_the_week_before(self):
        self.assertIn("the week before", self.build())
        (self.folder / "snapshots/2031-05-11.json").unlink()
        self.write("snapshots/2031-05-04.json", week("2031-05-04"))
        self.assertNotIn("the week before", self.build())

    def test_a_pretend_day_that_is_not_a_date_is_refused(self):
        self.write("company.json", dict(self.read("company.json"), pretend_today="<img onerror=x>"))
        with self.assertRaises(Refused):
            self.build(today=None)

    def test_page_loads_nothing_from_outside(self):
        page = self.build()
        for text in ("http://", "https://", "src=", "@import", "url("):
            self.assertNotIn(text, page)

    def test_made_up_data_is_labelled(self):
        self.assertNotIn("made up", self.build())
        self.write("company.json", dict(self.read("company.json"), made_up=True))
        self.assertIn("made up", self.build())

    def test_spend_before_tracking_is_flagged(self):
        self.assertNotIn("no tracking check", self.build())
        self.write("channels.json", [{"name": "Posters", "stage": "testing"}])
        self.assertIn("no tracking check", self.build())
        self.write("channels.json", [{"name": "Posters", "stage": "testing", "tracking_checked_on": "2031-05-12"}])
        self.assertIn("no tracking check", self.build())
        for day in ("2031-05-11", "2031-05-18"):
            self.write(f"snapshots/{day}.json", week(day, spend=0))
        self.assertNotIn("no tracking check", self.build())

    def test_a_snapshot_with_missing_or_bad_numbers_is_refused(self):
        for bad in ({"visits": None}, {"orders": "ten"}, {"spend": -1}, {"spend": True}):
            with self.subTest(bad):
                self.write("snapshots/2031-05-18.json", week("2031-05-18", **bad))
                with self.assertRaises(Refused):
                    self.build()

    def test_a_channel_nobody_listed_is_refused(self):
        self.write("snapshots/2031-05-18.json", week("2031-05-18", name="Radio"))
        with self.assertRaises(Refused):
            self.build()

    def test_a_snapshot_with_no_channels_or_one_listed_twice_is_refused(self):
        row = week("2031-05-18")["channels"][0]
        for rows in (None, [], [row, row]):
            with self.subTest(rows):
                self.write("snapshots/2031-05-18.json", {"week_ending": "2031-05-18", "channels": rows})
                with self.assertRaises(Refused):
                    self.build()

    def test_no_snapshots_is_refused(self):
        for path in (self.folder / "snapshots").iterdir():
            path.unlink()
        with self.assertRaises(Refused):
            self.build()
