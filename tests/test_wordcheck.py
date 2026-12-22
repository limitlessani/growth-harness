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

    def test_a_phrase_split_over_lines_is_still_found(self):
        for name, text in (
            ("ad.svg", '<svg><text y="1">world</text><text y="2">class</text></svg>'),
            ("ad.svg", '<svg><text><tspan x="0" dy="9">world</tspan><tspan x="0" dy="9">class</tspan></text></svg>'),
            ("ad.html", "<p>world<br>class</p>"),
            ("ad.html", "<p>world<br/>class</p>"),
        ):
            with self.subTest(text):
                self.assertTrue(self.check(text, name).failed)

    def test_markdown_marks_cannot_hide_a_word(self):
        for text in ("_world class_ bread", "world *class*", "**world** **class**", "wor**ld** class",
                     "[world](x.html) class", "> world\n> class", "wor<b>ld</b> class"):
            with self.subTest(text):
                self.assertTrue(self.check(text, "ad.md").failed)

    def test_unusual_characters_cannot_hide_a_word(self):
        self.write("words.json", {"never": [{"word": "guilt-free"}, {"word": "caf\u00e9"}, {"word": "baker's best"}]})
        for text in ("guilt\u2010free", "guilt\u2013free", "gui\u200blt-free", "gui\u00adlt-free",
                     "\uff47uilt-free", "cafe\u0301", "baker\u2019s best"):
            with self.subTest(ascii(text)):
                self.write("ads/ad.txt", text)
                self.assertTrue(wordcheck.check(self.folder / "words.json", [self.folder / "ads"]).failed)

    def test_raw_text_blocks_in_svg_are_copy(self):
        self.assertTrue(self.check("<svg><text><![CDATA[world class]]></text></svg>", "ad.svg").failed)

    def test_page_description_and_button_values_are_copy(self):
        for text in ('<meta name="description" content="world class">', '<input value="world class">'):
            with self.subTest(text):
                self.assertTrue(self.check(text, "ad.html").failed)

    def test_a_word_list_in_the_wrong_shape_is_refused(self):
        for bad in ([], {"never": "artisan"}, {"never": [5]}, {"never": [{"word": 5}]},
                    {"never": [{"word": "a", "also": "b"}]}, {"Never": [{"word": "a"}], "careful": [{"word": "b"}]}):
            with self.subTest(bad), self.assertRaises(Refused):
                self.write("words.json", bad)
                self.write("ads/ad.txt", "x")
                wordcheck.check(self.folder / "words.json", [self.folder / "ads"])

    def test_a_word_can_be_listed_without_extras(self):
        self.write("words.json", {"never": ["artisan"]})
        self.assertTrue(self.check_only("Artisan loaf").failed)

    def check_only(self, text):
        self.write("ads/ad.txt", text)
        return wordcheck.check(self.folder / "words.json", [self.folder / "ads"])

    def test_alt_text_is_copy_but_styles_and_comments_are_not(self):
        self.assertTrue(self.check('<img alt="world class loaf">', "ad.html").failed)
        self.assertFalse(self.check("<style>/* world class */</style><!-- world class -->", "ad.html").failed)

    def test_odd_spaces_match(self):
        self.assertTrue(self.check("world\u00a0class").failed)

    def test_nothing_to_read_is_refused_not_passed(self):
        (self.folder / "empty").mkdir()
        for path in ("empty", "missing.txt"):
            with self.subTest(path), self.assertRaises(Refused):
                wordcheck.check(self.folder / "words.json", [self.folder / path])

    def test_files_it_cannot_read_are_reported(self):
        self.write("ads/photo.png", "x")
        self.assertEqual([p.name for p in self.check("Bread").not_read], ["photo.png"])
