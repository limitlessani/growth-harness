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
    """Write to a side file first, so a failed write cannot leave half a file."""
    path = Path(path)
    side = path.with_name(path.name + ".tmp")
    if side.is_symlink() or side.exists():
        side.unlink()
    try:
        with open(side, "x", encoding="utf-8") as file:  # "x" never writes through a link
            file.write(text)
        os.replace(side, path)
    finally:
        if side.exists():
            side.unlink()


def write_json(path, data):
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def is_date(text):
    try:
        return datetime.date.fromisoformat(text).isoformat() == text
    except (TypeError, ValueError):
        return False


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def is_list_of(kind, value):
    return isinstance(value, list) and all(isinstance(item, kind) for item in value)


def load(folder):
    company = read_json(Path(folder) / "company.json")
    if not isinstance(company, dict):
        raise Refused("company.json must hold one { } block. See starter/company.json")
    problems = [f"{key} is missing, or is not text" for key in ("name", "currency") if not is_text(company.get(key))]
    if not isinstance(company.get("what", ""), str):
        problems.append("what must be text")
    names, steps = company.get("approvers"), company.get("funnel")
    if not names or not is_list_of(str, names) or not all(map(is_text, names)):
        problems.append('approvers must be a list of names, like ["Your name"]')
    if not is_list_of(dict, steps) or len(steps) < 2:
        problems.append("funnel needs a list of at least two steps")
    elif not all(is_text(step.get("key")) and is_text(step.get("label")) for step in steps):
        problems.append("every funnel step needs a key and a label")
    if problems:
        raise Refused("company.json is not complete:", problems)
    return company


def load_channels(folder):
    channels = read_json(Path(folder) / "channels.json")
    if not is_list_of(dict, channels):
        raise Refused("channels.json must hold a list of channels. See starter/channels.json")
    names = [channel.get("name") for channel in channels]
    if not all(map(is_text, names)) or len(set(names)) != len(names):
        raise Refused("channels.json: every channel needs its own name")
    if not all(isinstance(channel.get(key) or "", str) for channel in channels for key in ("stage", "next")):
        raise Refused("channels.json: stage and next must be text")
    return channels


def today_for(folder, asked=None):
    """The day to work from: --today, then the example's pretend day, then the real one."""
    day = asked or load(folder).get("pretend_today") or datetime.date.today().isoformat()
    if not is_date(day):
        raise Refused(f"{day} is not a date like 2031-04-07")
    return day
