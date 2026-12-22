from harness import grid
from harness.company import Refused
from tests.helpers import FolderTest

HEAD = "| id | name | angle | format | look | opening | idea |\n|---|---|---|---|---|---|---|\n"


def rows(count):
    """Spread cells: with five values an axis, no pair matches on more than one."""
    cells = [(a, f, (a + f) % 5, (a + 2 * f) % 5) for a in range(5) for f in range(5)]
    return ["| C%02d | n%d | a%d | f%d | l%d | o%d | text |" % ((i, i) + c)
            for i, c in enumerate(cells[:count], 1)]


class GridCheck(FolderTest):
    def problems(self, lines):
        return grid.check(self.write("grid.md", "# Grid\n\nNotes\n\n" + HEAD + "\n".join(lines) + "\n\nMore"))

    def test_a_spread_grid_passes(self):
        self.assertEqual(self.problems(rows(12)), [])

    def test_fewer_than_ten_concepts_fails(self):
        self.assertIn("10", self.problems(rows(9))[0])

    def test_two_concepts_too_alike_fails_and_names_both(self):
        lines = rows(10) + ["| C99 | copy | A0 | f0 | l9 | o9 | text |"]
        found = self.problems(lines)
        self.assertEqual(len(found), 1)
        self.assertIn("C01", found[0])
        self.assertIn("C99", found[0])
        self.assertIn("angle", found[0])

    def test_empty_cell_and_repeated_id_fail(self):
        lines = rows(11)
        lines[0] = "| C02 | n | | f0 | l0 | o0 | text |"
        text = "\n".join(self.problems(lines))
        self.assertIn("angle", text)
        self.assertIn("C02", text)

    def test_a_file_with_no_grid_is_refused(self):
        with self.assertRaises(Refused):
            grid.check(self.write("grid.md", "nothing here"))

    def test_a_missing_file_is_refused(self):
        with self.assertRaises(Refused):
            grid.check(self.folder / "none.md")
