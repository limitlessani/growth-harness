from harness import changelog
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

    def test_no_check_date(self):
        self.assertIn("check_on", self.refused(check_on=None))

    def test_check_date_must_be_a_real_date(self):
        self.assertIn("check_on", self.refused(check_on="2031-02-30"))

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

    def test_made_up_data_is_labelled(self):
        self.assertNotIn("made up", changelog.render(self.folder))
        self.write("company.json", dict(self.read("company.json"), made_up=True))
        self.assertIn("made up", changelog.render(self.folder))
