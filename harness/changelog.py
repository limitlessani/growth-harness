"""The change log. Each entry holds a guess, and later the answer.

A change is refused unless it has an expected result, a day to check it and a
person who approved it. It can only be closed with a real result and a decision.
"""
import re
from pathlib import Path

from . import company
from .company import Refused, is_date

FILE = "changes.json"
OPENING = ("date", "area", "what", "why", "expected", "check_on", "approved_by")
CLOSING = ("actual", "decision", "learned", "decided_by", "closed_on")
DECISIONS = ("keep", "stop", "change")
PLACEHOLDERS = {"", "tbd", "tbc", "todo", "n/a", "na", "none", "unknown", "-"}


def blank(value):
    return not isinstance(value, str) or value.strip(" .?!\t\n").lower() in PLACEHOLDERS


def approver_problem(field, value, approvers):
    if not blank(value) and value not in approvers:
        return f"{field}: {value} is not on the approver list in company.json ({', '.join(approvers)})"


def problems_with(entry, approvers):
    found = [f"{field} is missing" for field in OPENING if blank(entry.get(field))]
    found.append(approver_problem("approved_by", entry.get("approved_by"), approvers))
    for field in ("date", "check_on"):
        if not blank(entry.get(field)) and not is_date(entry[field]):
            found.append(f"{field}: {entry[field]} is not a date like 2031-04-07")
    if is_date(entry.get("date")) and is_date(entry.get("check_on")) and entry["check_on"] <= entry["date"]:
        found.append("check_on must be later than date")

    if entry.get("status") == "closed":
        found += [f"{field} is missing" for field in CLOSING if blank(entry.get(field))]
        found.append(approver_problem("decided_by", entry.get("decided_by"), approvers))
        if not blank(entry.get("decision")) and entry["decision"] not in DECISIONS:
            found.append(f"decision must be one of: {', '.join(DECISIONS)}")
        if not blank(entry.get("closed_on")) and not is_date(entry["closed_on"]):
            found.append(f"closed_on: {entry['closed_on']} is not a date like 2031-04-07")
        elif all(is_date(entry.get(field)) for field in ("closed_on", "check_on", "date")):
            if entry["closed_on"] < entry["date"]:
                found.append(f"it cannot close on {entry['closed_on']}, before it began on {entry['date']}")
            elif entry["closed_on"] < entry["check_on"] and blank(entry.get("closed_early")):
                found.append(f"check_on is {entry['check_on']}. To close before that, give a reason with --early")
    elif entry.get("status") == "open":
        found += [f"{field} is filled in, but the change is still open" for field in CLOSING if entry.get(field)]
    else:
        found.append("status must be open or closed")
    return [problem for problem in found if problem]


def load(folder):
    """Read the log. Entries typed in by hand have to follow the same rules."""
    entries = company.read_json(Path(folder) / FILE)
    if not company.is_list_of(dict, entries):
        raise Refused(f"{FILE} must hold a list of changes. An empty log is []")
    approvers = company.load(folder)["approvers"]
    found, seen = [], set()
    for number, entry in enumerate(entries, 1):
        name = entry.get("id")
        if not company.is_text(name):
            name = f"entry {number}"
            found.append(f"{name}: id is missing, or is not text")
        if name in seen:
            found.append(f"{name}: this id is used twice")
        seen.add(name)
        found += [f"{name}: {problem}" for problem in problems_with(entry, approvers)]
    if found:
        raise Refused(f"{FILE} has entries that break the rules:", found)
    return entries


def add(folder, draft):
    entries = load(folder)
    if not isinstance(draft, dict):
        raise Refused("Not added. The file must hold one change. See starter/change.json")
    entry = {"id": draft.get("id") or ""}
    entry.update({field: draft.get(field) for field in OPENING})
    entry["status"] = "open"
    found = problems_with(entry, company.load(folder)["approvers"])
    if not isinstance(entry["id"], str):
        found.append("id must be text. Leave it out and I will make one")
    if draft.get("status", "open") != "open":
        found.append("status: a new change starts open. Close it when you have the result")
    if found:
        raise Refused("Not added. This change needs:", found)
    if not entry["id"]:
        words = re.findall(r"[a-z0-9]+", entry["what"].lower())[:7]
        entry["id"] = "-".join([entry["date"]] + words)
    if any(entry["id"] == other["id"] for other in entries):
        raise Refused(f"Not added. There is already a change called {entry['id']}")
    company.write_json(Path(folder) / FILE, entries + [entry])
    return entry


def close(folder, change_id, today, actual, decision, learned, decided_by, early=None):
    entries = load(folder)
    entry = next((e for e in entries if e["id"] == change_id), None)
    if entry is None:
        raise Refused(f"There is no change called {change_id}")
    if entry["status"] == "closed":
        raise Refused(f"{change_id} was already closed on {entry['closed_on']}")
    entry.update(status="closed", actual=actual, decision=decision, learned=learned,
                 decided_by=decided_by, closed_on=today)
    if early:
        entry["closed_early"] = early
    found = problems_with(entry, company.load(folder)["approvers"])
    if found:
        raise Refused("Not closed. This change needs:", found)
    company.write_json(Path(folder) / FILE, entries)
    return entry


def due(entries, today):
    waiting = [e for e in entries if e["status"] == "open" and e["check_on"] <= today]
    return sorted(waiting, key=lambda e: e["check_on"])


def newest_first(entries, field="date"):
    return sorted(entries, key=lambda e: e[field], reverse=True)


def render(folder):
    about = company.load(folder)
    lines = [f"# Change log: {' '.join(about['name'].split())}", ""]
    if about.get("made_up"):
        lines += ["**This company and every number here are made up.**", ""]
    lines += ["This page is written by `growth.py log`. Edit `changes.json`, not this file.", ""]
    for e in newest_first(load(folder)):
        # One line per field, so text in a field cannot look like a heading or another field.
        e = {field: " ".join(str(value).split()) for field, value in e.items()}
        state = f"Closed: {e['decision']}" if e["status"] == "closed" else f"Open, check on {e['check_on']}"
        lines += [f"## {e['date']}: {e['what']}", "", f"{e['area']}. {state}.", "",
                  f"- **Why:** {e['why']}",
                  f"- **Expected:** {e['expected']}",
                  f"- **Check on:** {e['check_on']}",
                  f"- **Approved by:** {e['approved_by']}"]
        if e["status"] == "closed":
            lines += [f"- **What happened:** {e['actual']}",
                      f"- **Decision:** {e['decision']}, by {e['decided_by']} on {e['closed_on']}",
                      f"- **Learned:** {e['learned']}"]
            if e.get("closed_early"):
                lines.append(f"- **Closed early because:** {e['closed_early']}")
        lines.append("")
    return "\n".join(lines)
