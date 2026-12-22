"""Check that a concept grid really holds different ideas, not one idea ten times."""
import re
from itertools import combinations
from pathlib import Path

from .company import Refused

AXES = ("angle", "format", "look", "opening")
MINIMUM = 10
MOST_SHARED = 1


def cells(line):
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def read(path):
    """Read the first Markdown table that has an id column and all four axes."""
    if not Path(path).is_file():
        raise Refused(f"There is no file at {path}")
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    for start, line in enumerate(lines):
        head = [cell.lower() for cell in cells(line)]
        if line.strip().startswith("|") and {"id", *AXES} <= set(head):
            rows = []
            for row in lines[start + 1:]:
                if not row.strip().startswith("|"):
                    break
                if set("".join(cells(row))) <= set("-: ") and "-" in row:
                    continue
                rows.append(dict(zip(head, cells(row))))
            return rows
    raise Refused(f"{path} has no table with the columns id, {', '.join(AXES)}")


def check(path):
    rows, problems = read(path), []
    if len(rows) < MINIMUM:
        problems.append(f"There are {len(rows)} concepts. Write at least {MINIMUM}")
    seen = set()
    for number, row in enumerate(rows, 1):
        if not row["id"] or row["id"].lower() in seen:
            problems.append(f"Row {number}: the id is empty or used twice ({row['id']})")
        seen.add(row["id"].lower())
        problems += [f"{row['id']}: {axis} is empty" for axis in AXES if not row.get(axis)]
    for axis in AXES:
        used = {row_value(row, axis) for row in rows} - {""}
        if len(used) > max(len(rows), MINIMUM) / 2:
            problems.append(f"{axis} has {len(used)} different values. Reuse a short list, at most half as many as "
                            "there are concepts, or the check cannot see which ones are alike")
    for one, two in combinations(rows, 2):
        same = [axis for axis in AXES if row_value(one, axis) and row_value(one, axis) == row_value(two, axis)]
        if len(same) > MOST_SHARED:
            problems.append(f"{one['id']} and {two['id']} are too alike: same {' and '.join(same)}")
    return problems


def row_value(row, axis):
    """The choice without case, spacing or marks, so "**The moment**." equals "the moment"."""
    return re.sub(r"[\W_]+", " ", row.get(axis, "")).strip().lower()
