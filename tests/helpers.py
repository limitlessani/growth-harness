import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def entry(**changes):
    """A change that follows every rule. Tests break one thing at a time."""
    base = {
        "date": "2031-05-01",
        "area": "Posters",
        "what": "Move the poster to the door",
        "why": "People walk past the wall",
        "expected": "Scans go from 10 to 15 a week",
        "check_on": "2031-05-15",
        "approved_by": "Ida",
    }
    base.update(changes)
    return base


class FolderTest(unittest.TestCase):
    """Gives each test its own small company folder."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        self.write("company.json", {
            "name": "Test Co",
            "currency": "$",
            "approvers": ["Ida"],
            "funnel": [
                {"key": "visits", "label": "Visits"},
                {"key": "orders", "label": "Orders", "one": "order"},
                {"key": "repeats", "label": "Repeat orders"},
            ],
        })
        self.write("changes.json", [])
        self.write("channels.json", [
            {"name": "Posters", "stage": "running",
             "tracking_checked_on": "2031-04-20", "next": "Try the door"},
        ])

    def write(self, name, data):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        text = data if isinstance(data, str) else json.dumps(data)
        path.write_text(text, encoding="utf-8")
        return path

    def read(self, name):
        return json.loads((self.folder / name).read_text(encoding="utf-8"))
