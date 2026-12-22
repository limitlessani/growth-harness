from harness import wordcheck
from harness.company import Refused
from tests.helpers import FolderTest


class WordCheck(FolderTest):
    def setUp(self):
        super().setUp()
        self.write("words.json", {
            "never": [{"word": "world class", "also": ["best in class"], "instead": "say what it does"}],
            "careful": [{"word": "free", "instead": "say what is free"}],
        })

    def check(self, text, name="ad.txt"):
        self.write("ads/" + name, text)
        return wordcheck.check(self.folder / "words.json", [self.folder / "ads"])

    def test_clean_copy_passes(self):
        result = self.check("Bread, half baked.")
        self.assertEqual((result.failed, result.hits), (False, []))

    def test_a_never_word_fails_and_gives_line_and_fix(self):
        result = self.check("Hello.\nA World\nClass loaf")
        self.assertTrue(result.failed)
        self.assertEqual(result.hits[0].line, 2)
        self.assertEqual(result.hits[0].instead, "say what it does")

    def test_other_forms_fail_too(self):
        self.assertTrue(self.check("Best in class bread").failed)

    def test_a_careful_word_is_shown_but_does_not_fail(self):
        result = self.check("Free delivery")
        self.assertFalse(result.failed)
        self.assertEqual(len(result.hits), 1)

    def test_only_whole_words_count(self):
        self.assertEqual(self.check("Freedom and carefree").hits, [])

    def test_html_tags_cannot_hide_a_word(self):
        result = self.check("<p>\nworld <b>cl</b>ass</p>", "ad.html")
        self.assertTrue(result.failed)
        self.assertEqual(result.hits[0].line, 2)

    def test_words_in_separate_html_blocks_are_not_joined(self):
        self.assertFalse(self.check("<p>world</p><p>class</p>", "ad.html").failed)

    def test_alt_text_is_copy_but_styles_and_comments_are_not(self):
        self.assertTrue(self.check('<img alt="world class loaf">', "ad.html").failed)
        self.assertFalse(self.check("<style>/* world class */</style><!-- world class -->", "ad.html").failed)

    def test_curly_quotes_and_odd_spaces_match(self):
        self.assertTrue(self.check("world\u00a0class").failed)

    def test_nothing_to_read_is_refused_not_passed(self):
        (self.folder / "empty").mkdir()
        for path in ("empty", "missing.txt"):
            with self.subTest(path), self.assertRaises(Refused):
                wordcheck.check(self.folder / "words.json", [self.folder / path])

    def test_files_it_cannot_read_are_reported(self):
        self.write("ads/photo.png", "x")
        self.assertEqual([p.name for p in self.check("Bread").not_read], ["photo.png"])
