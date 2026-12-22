"""Check ad copy against a company's own word list (words.json).

"never" words fail the check. "careful" words are shown so a person can look.
"""
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import NamedTuple

from . import company
from .company import Refused

READS = {".txt", ".md", ".html", ".htm", ".svg"}
INLINE = {"a", "abbr", "b", "em", "i", "mark", "small", "span", "strong", "sub", "sup", "tspan", "u", "wbr"}
SEEN_BY_READERS = {"alt", "title", "aria-label", "placeholder"}
SAME = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u00a0": " ", "\u2011": "-"}
BREAK = "\0"  # stops a phrase from matching across two separate blocks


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
        self.text, self.lines, self.hidden = "", [], 0
        self.feed(source)
        self.close()

    def put(self, text):
        line = self.getpos()[0]
        for char in text:
            self.text += char
            self.lines.append(line)
            line += char == "\n"

    def handle_starttag(self, tag, attrs):
        if tag not in INLINE:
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

    def handle_data(self, data):
        if not self.hidden:
            self.put(data)


def read(path):
    source = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".html", ".htm", ".svg"}:
        page = PageText(source)
        text, lines = page.text, page.lines
    else:
        text, lines, line = source, [], 1
        for char in source:
            lines.append(line)
            line += char == "\n"
    return "".join(SAME.get(char, char) for char in text), lines


def pattern(phrase):
    words = r"\s+".join(re.escape(word) for word in phrase.split())
    return re.compile(rf"(?<!\w){words}(?!\w)", re.IGNORECASE)


def load_rules(words_file):
    listed, rules = company.read_json(words_file), []
    for level in ("never", "careful"):
        for rule in listed.get(level, []):
            for phrase in [rule.get("word", "")] + rule.get("also", []):
                if not phrase.strip():
                    raise Refused(f"{words_file} has an empty word under {level}")
                rules.append((level, pattern(phrase), rule.get("instead", "")))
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
