from harness import changelog, company
from harness.company import Refused
from tests.helpers import FolderTest, entry


class AddingAChange(FolderTest):
    def refused(self, **changes):
        with self.assertRaises(Refused) as caught:
            changelog.add(self.folder, entry(**changes))
        self.assertEqual(self.read("changes.json"), [], "a refused entry must not be saved")
        return str(caught.exception)

    def test_a_complete_entry_is_saved_as_open(self):
        saved = changelog.add(self.folder, entry())
        self.assertEqual(self.read("changes.json"), [saved])
        self.assertEqual(saved["status"], "open")
        self.assertEqual(saved["id"], "2031-05-01-move-the-poster-to-the-door")

    def test_no_expected_result(self):
        self.assertIn("expected", self.refused(expected="  "))

    def test_a_placeholder_is_not_an_expected_result(self):
        self.assertIn("expected", self.refused(expected="TBD"))
        self.assertIn("expected", self.refused(expected="tbd."))

    def test_no_check_date(self):
        self.assertIn("check_on", self.refused(check_on=None))

    def test_check_date_must_be_a_real_date(self):
        for bad in ("2031-02-30", "20310520", "20 May"):
            self.assertIn("check_on", self.refused(check_on=bad))

    def test_check_date_must_come_after_the_change(self):
        self.assertIn("check_on", self.refused(check_on="2031-05-01"))

    def test_no_approver(self):
        self.assertIn("approved_by", self.refused(approved_by=""))

    def test_approver_must_be_on_the_company_list(self):
        self.assertIn("Ida", self.refused(approved_by="the agent"))

    def test_no_reason(self):
        self.assertIn("why", self.refused(why=""))

    def test_every_problem_is_named_at_once(self):
        message = self.refused(expected="", check_on="", approved_by="")
        for field in ("expected", "check_on", "approved_by"):
            self.assertIn(field, message)

    def test_same_id_twice(self):
        changelog.add(self.folder, entry())
        with self.assertRaises(Refused):
            changelog.add(self.folder, entry())

    def test_a_new_entry_cannot_arrive_already_closed(self):
        self.assertIn("status", self.refused(status="closed"))

    def test_id_must_be_text(self):
        for bad in (["a"], 5):
            self.assertIn("id", self.refused(id=bad))

    def test_a_draft_or_log_in_the_wrong_shape_is_refused(self):
        for bad in ([], "x", None):
            with self.subTest(draft=bad), self.assertRaises(Refused):
                changelog.add(self.folder, bad)
        for bad in ({}, ["a"], [None], 0):
            with self.subTest(log=bad), self.assertRaises(Refused):
                self.write("changes.json", bad)
                changelog.load(self.folder)

    def test_approvers_must_be_a_list_of_names(self):
        for bad in ("Ida Example", [1], [""], {"Ida": 1}):
            with self.subTest(bad), self.assertRaises(Refused):
                self.write("company.json", dict(self.read("company.json"), approvers=bad))
                changelog.add(self.folder, entry())

    def test_a_failed_write_leaves_the_old_file_whole(self):
        before = (self.folder / "changes.json").read_bytes()
        with self.assertRaises(UnicodeError):
            company.write_text(self.folder / "changes.json", "half \ud800")
        self.assertEqual((self.folder / "changes.json").read_bytes(), before)
        self.assertEqual(list(self.folder.glob("*.tmp")), [])

    def test_saving_never_writes_through_a_link(self):
        outside = self.folder / "outside.txt"
        outside.write_text("mine")
        for link in ("page.html", "page.html.tmp"):
            with self.subTest(link):
                (self.folder / link).symlink_to(outside)
                company.write_text(self.folder / "page.html", "new")
                self.assertEqual(outside.read_text(), "mine")
                self.assertEqual((self.folder / "page.html").read_text(), "new")

    def test_an_open_entry_cannot_already_hold_a_result(self):
        self.write("changes.json", [entry(id="x", status="open", actual="great")])
        with self.assertRaises(Refused):
            changelog.load(self.folder)

    def test_a_bad_entry_typed_into_the_file_by_hand_is_caught(self):
        self.write("changes.json", [entry(id="x", status="open", expected="")])
        with self.assertRaises(Refused) as caught:
            changelog.load(self.folder)
        self.assertIn("x", str(caught.exception))


class DueList(FolderTest):
    def test_open_changes_on_or_past_their_date_oldest_first(self):
        for what, day in (("today", "2031-05-20"), ("late", "2031-05-10"), ("later", "2031-05-21")):
            changelog.add(self.folder, entry(what=what, check_on=day))
        due = changelog.due(changelog.load(self.folder), "2031-05-20")
        self.assertEqual([e["what"] for e in due], ["late", "today"])

    def test_closed_changes_are_not_due(self):
        saved = changelog.add(self.folder, entry())
        changelog.close(self.folder, saved["id"], today="2031-05-15", actual="16 a week",
                        decision="keep", learned="Doors work", decided_by="Ida")
        self.assertEqual(changelog.due(changelog.load(self.folder), "2031-06-01"), [])


class ClosingAChange(FolderTest):
    def setUp(self):
        super().setUp()
        self.id = changelog.add(self.folder, entry())["id"]

    def close(self, **changes):
        fields = dict(today="2031-05-15", actual="9 a week", decision="stop",
                      learned="The door is worse", decided_by="Ida")
        fields.update(changes)
        return changelog.close(self.folder, self.id, **fields)

    def test_the_result_is_saved_next_to_what_was_expected(self):
        self.close()
        saved = self.read("changes.json")[0]
        self.assertEqual(saved["expected"], "Scans go from 10 to 15 a week")
        self.assertEqual(saved["actual"], "9 a week")
        self.assertEqual(saved["decision"], "stop")
        self.assertEqual(saved["closed_on"], "2031-05-15")

    def test_needs_result_lesson_known_decision_and_approver(self):
        for bad in ({"actual": ""}, {"learned": ""}, {"decision": "maybe"}, {"decided_by": "agent"}):
            with self.subTest(bad), self.assertRaises(Refused):
                self.close(**bad)
        self.assertEqual(self.read("changes.json")[0]["status"], "open")

    def test_closing_before_the_check_date_needs_a_reason(self):
        with self.assertRaises(Refused):
            self.close(today="2031-05-05")
        self.close(today="2031-05-05", early="The shop closed")
        self.assertEqual(self.read("changes.json")[0]["closed_early"], "The shop closed")

    def test_cannot_close_before_the_change_began(self):
        with self.assertRaises(Refused):
            self.close(today="2031-04-30", early="Oops")

    def test_cannot_close_twice_or_close_an_unknown_change(self):
        self.close()
        with self.assertRaises(Refused):
            self.close()
        self.id = "nope"
        with self.assertRaises(Refused):
            self.close()


class Rendering(FolderTest):
    def test_newest_first_with_expected_and_actual(self):
        old = changelog.add(self.folder, entry(what="Old one"))
        changelog.add(self.folder, entry(what="New one", date="2031-05-02"))
        changelog.close(self.folder, old["id"], today="2031-05-15", actual="9 a week",
                        decision="stop", learned="No", decided_by="Ida")
        text = changelog.render(self.folder)
        self.assertLess(text.index("New one"), text.index("Old one"))
        self.assertIn("Scans go from 10 to 15 a week", text)
        self.assertIn("9 a week", text)

    def test_line_breaks_in_a_field_cannot_fake_a_heading(self):
        changelog.add(self.folder, entry(what="W\n\n## Fake", expected="E\n- **Decision:** keep"))
        lines = changelog.render(self.folder).splitlines()
        self.assertEqual(len([l for l in lines if l.startswith("## ")]), 1)
        self.write("company.json", dict(self.read("company.json"), name="A\n## Fake"))
        self.assertNotIn("## Fake", changelog.render(self.folder).splitlines())
        self.assertFalse([l for l in lines if l.startswith("- **Decision")])

    def test_made_up_data_is_labelled(self):
        self.assertNotIn("made up", changelog.render(self.folder))
        self.write("company.json", dict(self.read("company.json"), made_up=True))
        self.assertIn("made up", changelog.render(self.folder))
