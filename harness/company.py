"""Reading and writing the files in a company folder."""
import datetime
import json
import os
from pathlib import Path


class Refused(Exception):
    """Something breaks a rule. The message lists every problem found."""

    def __init__(self, title, problems=()):
        super().__init__("\n".join([title] + ["  - " + p for p in problems]))


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Refused(f"There is no file at {path}")
    except json.JSONDecodeError as error:
        raise Refused(f"{path} is not valid JSON: line {error.lineno}, {error.msg}")


def write_text(path, text):
    """Write to a side file first, so a crash cannot leave half a file."""
    path = Path(path)
    side = path.with_name(path.name + ".tmp")
    side.write_text(text, encoding="utf-8")
    os.replace(side, path)


def write_json(path, data):
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def is_date(text):
    try:
        return datetime.date.fromisoformat(text).isoformat() == text
    except (TypeError, ValueError):
        return False


def load(folder):
    company = read_json(Path(folder) / "company.json")
    problems = [f"{key} is missing" for key in ("name", "currency", "approvers", "funnel") if not company.get(key)]
    if len(company.get("funnel") or []) < 2:
        problems.append("funnel needs at least two steps")
    if problems:
        raise Refused("company.json is not complete:", problems)
    return company


def today_for(folder, asked=None):
    """The day to work from: --today, then the example's pretend day, then the real one."""
    day = asked or load(folder).get("pretend_today") or datetime.date.today().isoformat()
    if not is_date(day):
        raise Refused(f"{day} is not a date like 2031-04-07")
    return day
