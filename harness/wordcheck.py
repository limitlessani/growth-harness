"""Check ad copy against a company's own word list (words.json).

"never" words fail the check. "careful" words are shown so a person can look.
"""
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from typing import NamedTuple

from . import company
from .company import Refused

READS = {".txt", ".md", ".html", ".htm", ".svg"}
INLINE = {"a", "abbr", "b", "code", "del", "em", "font", "i", "ins", "mark", "q", "s", "small", "span", "strong", "sub",
          "sup", "textpath", "tspan", "u", "wbr"}
MOVES_TEXT = {"x", "y", "dy"}  # a tspan with one of these starts a new line
SEEN_BY_READERS = {"alt", "title", "aria-label", "placeholder", "content", "value"}
SAME = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2010": "-", "\u2013": "-", "\u2212": "-"}
BREAK = " "  # a phrase that runs over two lines or blocks still counts
MARKDOWN = re.compile(r"</?[a-zA-Z][^>]*>|[*~`\[]|\]\([^)]*\)|\]|(?<![^\W_])_+|_+(?![^\W_])|^[ \t]*>+", re.MULTILINE)


class Hit(NamedTuple):
    level: str
    file: Path
    line: int
    found: str
    instead: str


class Result(NamedTuple):
    hits: list
    files: list
    not_read: list

    @property
    def failed(self):
        return any(hit.level == "never" for hit in self.hits)


class PageText(HTMLParser):
    """Collects what a reader sees, and the line each character came from."""

    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.text, self.lines, self.hidden = [], [], 0
        self.feed(source)
        self.close()

    def put(self, text):
        line = self.getpos()[0]
        for char in text:
            self.text.append(char)
            self.lines.append(line)
            line += char == "\n"

    def handle_starttag(self, tag, attrs):
        if tag not in INLINE or (tag == "tspan" and MOVES_TEXT & {name for name, _ in attrs}):
            self.put(BREAK)
        self.hidden += tag in ("style", "script")
        for name, value in attrs:
            if name in SEEN_BY_READERS and value:
                self.put(BREAK + value + BREAK)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.hidden -= tag in ("style", "script")

    def handle_endtag(self, tag):
        self.hidden -= tag in ("style", "script") and self.hidden > 0
        if tag not in INLINE:
            self.put(BREAK)

    def unknown_decl(self, data):
        if data.startswith("CDATA["):
            self.handle_data(data[len("CDATA["):])

    def handle_data(self, data):
        if not self.hidden:
            self.put(data)


def plain(text):
    """One spelling for each character: straight quotes, no accents joined on, nothing invisible."""
    text = unicodedata.normalize("NFKD", text)
    return "".join(SAME.get(char, char) for char in text if unicodedata.category(char) != "Cf")


def read(path):
    """Give back the text to search, and the line number of each character in it."""
    source, kind = path.read_text(encoding="utf-8-sig"), path.suffix.lower()
    if kind in {".html", ".htm", ".svg"}:
        page = PageText(source)
        chars, lines = page.text, page.lines
    else:
        skip = set()
        if kind == ".md":
            skip = {i for mark in MARKDOWN.finditer(source) for i in range(*mark.span())}
        chars, lines, line = [], [], 1
        for i, char in enumerate(source):
            if i not in skip:
                chars.append(char)
                lines.append(line)
            line += char == "\n"
    chars = [plain(char) for char in chars]
    return "".join(chars), [line for char, line in zip(chars, lines) for _ in char]


def pattern(phrase):
    words = r"\s+".join(re.escape(word) for word in plain(phrase).split())
    return re.compile(rf"(?<!\w){words}(?!\w)", re.IGNORECASE)


def load_rules(words_file):
    listed, rules = company.read_json(words_file), []
    if not isinstance(listed, dict) or set(listed) - {"never", "careful"}:
        raise Refused(f"{words_file} must hold two lists: never and careful. See starter/words.json")
    for level in ("never", "careful"):
        if not isinstance(listed.get(level, []), list):
            raise Refused(f"{words_file}: {level} must be a list")
        for rule in listed.get(level, []):
            rule = {"word": rule} if isinstance(rule, str) else rule
            also = rule.get("also", []) if isinstance(rule, dict) else None
            if not isinstance(also, list) or not all(map(company.is_text, [rule.get("word")] + also)):
                raise Refused(f"{words_file}: every entry under {level} needs a word, and also must be a list of words")
            for phrase in [rule["word"]] + also:
                rules.append((level, pattern(phrase), str(rule.get("instead", ""))))
    if not rules:
        raise Refused(f"{words_file} has no words in it, so there is nothing to check against")
    return rules


def check(words_file, paths):
    rules, files, not_read, hits = load_rules(words_file), [], [], []
    for path in map(Path, paths):
        if not path.exists():
            raise Refused(f"There is no file at {path}")
        inside = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]
        for file in inside:
            (files if file.suffix.lower() in READS else not_read).append(file)
    if not files:
        raise Refused("There is no copy to check. I read " + ", ".join(sorted(READS)) + " files")
    for file in files:
        text, lines = read(file)
        for level, look_for, instead in rules:
            for match in look_for.finditer(text):
                hits.append(Hit(level, file, lines[match.start()], " ".join(match.group().split()), instead))
    return Result(sorted(hits, key=lambda h: (str(h.file), h.line)), files, not_read)
