"""Build the weekly review page: one HTML file, no scripts, nothing loaded from outside."""
import datetime
import math
from html import escape
from pathlib import Path

from . import changelog, company
from .company import Refused, is_date

CSS = (Path(__file__).parent / "dashboard.css").read_text(encoding="utf-8")
WEEKS_SHOWN = 8


def is_count(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def load_weeks(folder, steps, channels, today):
    """Read every snapshot, oldest first, and refuse ones with gaps."""
    weeks, found = [], []
    for path in sorted((Path(folder) / "snapshots").glob("*.json")):
        week = company.read_json(path)
        if not isinstance(week, dict) or not company.is_list_of(dict, week.get("channels") or []):
            found.append(f"{path.name}: this is not a snapshot. See starter/snapshot.json")
            continue
        if not is_date(week.get("week_ending")):
            found.append(f"{path.name}: week_ending is not a date like 2031-04-06")
        elif path.stem != week["week_ending"]:
            found.append(f"{path.name}: the file name and week_ending ({week['week_ending']}) do not match")
        elif week["week_ending"] > today:
            found.append(f"{path.name}: this week has not ended yet. Today is {today}")
        rows = week.get("channels") or []
        names = [row.get("name") for row in rows]
        if not rows:
            found.append(f"{path.name}: there are no channels in it")
        found += [f"{path.name}: {name} is in it twice" for name in channels if names.count(name) > 1]
        for row in rows:
            name = row.get("name")
            if name not in list(channels):
                found.append(f"{path.name}: {name} is not in channels.json")
            for key in ["spend"] + [step["key"] for step in steps]:
                if not is_count(row.get(key)):
                    found.append(f"{path.name}: {name} needs a number for {key}")
        weeks.append(week)
    if found:
        raise Refused("The page was not built. Fix the snapshots first:", found)
    if not weeks:
        raise Refused("There are no snapshots yet. Fill in a copy of starter/snapshot.json and save it in snapshots/")
    return sorted(weeks, key=lambda week: week["week_ending"])


def total(week, key):
    return sum(row[key] for row in week["channels"]) if week else None


def number(value):
    return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.2f}"


def cost(spend, count, sign):
    if not count:
        return "none yet"
    return f"{sign}{spend / count:,.2f}" if spend else "no spend"


def spend_per(step):
    return f"Spend per {step.get('one') or step['label'].lower()}"


def share(part, whole):
    return f"{100 * part / whole:.0f}%" if whole else "none yet"


def late(entry, today):
    days = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(entry["check_on"])).days
    return "due today" if days == 0 else f"{days} day{'s' if days != 1 else ''} late"


def section(title, body, note="", kind=""):
    note = f'<p class="note">{note}</p>' if note else ""
    return f'<section class="{kind}"><h2>{title}</h2>{note}{body}</section>'


def change_cards(entries, tag):
    cards = "".join(
        f'<li><p class="tag">{escape(tag(e))}</p><h3>{escape(e["what"])}</h3>'
        f'<p class="where">{escape(e["area"])}, since {e["date"]}</p>'
        f'<p><b>Expected</b> {escape(e["expected"])}</p></li>' for e in entries)
    return f'<ul class="cards">{cards}</ul>'


def lesson_cards(entries):
    cards = "".join(
        f'<li class="{e["decision"]}"><p class="tag">{escape(e["decision"])}</p><h3>{escape(e["what"])}</h3>'
        f'<p class="where">{escape(e["area"])}, decided by {escape(e["decided_by"])} on {e["closed_on"]}</p>'
        f'<dl><dt>Expected</dt><dd>{escape(e["expected"])}</dd><dt>Happened</dt><dd>{escape(e["actual"])}</dd>'
        f'<dt>Learned</dt><dd class="learned">{escape(e["learned"])}</dd></dl></li>' for e in entries)
    return f'<ul class="lessons">{cards}</ul>'


def tiles(week, before, first, last, sign):
    ending = [datetime.date.fromisoformat(w["week_ending"]) for w in (week, before) if w]
    when = "the week before" if before and (ending[0] - ending[1]).days == 7 else "in the last snapshot"

    def tile(label, now, then):
        was = f"{then} {when}" if then is not None else "first week"
        return f'<div><p>{escape(label)}</p><strong>{now}</strong><small>{was}</small></div>'

    def price(w):
        return cost(total(w, "spend"), total(w, first["key"]), sign) if w else None

    def count(key, mark=""):
        return [mark + number(total(w, key)) if w else None for w in (week, before)]

    return '<div class="tiles">' + "".join([
        tile("Spend", *count("spend", sign)),
        tile(first["label"], *count(first["key"])),
        tile(spend_per(first), price(week), price(before)),
        tile(last["label"], *count(last["key"]))]) + "</div>"


def funnel(week, steps):
    top = max([total(week, step["key"]) for step in steps] + [1])
    rows, previous = "", None
    for step in steps:
        count = total(week, step["key"])
        of = "" if previous is None else f"{share(count, previous)} of the step above"
        rows += (f'<li><span>{escape(step["label"])}</span><strong>{number(count)}</strong>'
                 f'<i style="width:{100 * count / top:.1f}%"></i><small>{of}</small></li>')
        previous = count
    return f'<ol class="funnel">{rows}</ol>'


def trend(weeks, step):
    counts = [total(week, step["key"]) for week in weeks]
    top = max(counts + [1])
    bars = "".join(
        f'<li title="Week ending {week["week_ending"]}: {number(count)}"><b>{number(count)}</b>'
        f'<i style="height:{100 * count / top:.1f}px"></i><small>{week["week_ending"][5:]}</small></li>'
        for week, count in zip(weeks, counts))
    return f'<figure><figcaption>{escape(step["label"])}, by week ending</figcaption><ol class="trend">{bars}</ol></figure>'


def channel_table(week, channels, steps, sign):
    rows = {row["name"]: row for row in week["channels"]}
    first = steps[-2]
    heads = ["Channel", "Stage", "Spend"] + [s["label"] for s in steps] + [spend_per(first), "Next"]
    body = ""
    for channel in channels:
        row = rows.get(channel["name"])
        values = [channel.get("stage") or "no stage"]
        if row:
            values += [sign + number(row["spend"])] + [number(row[s["key"]]) for s in steps]
            values.append(cost(row["spend"], row[first["key"]], sign))
        else:
            values += ["no data"] * (len(heads) - 3)
        values.append(channel.get("next") or "")
        body += f'<tr><th scope="row">{escape(channel["name"])}</th>' + "".join(
            f'<td data-label="{escape(head)}">{escape(value)}</td>' for head, value in zip(heads[1:], values)) + "</tr>"
    return ('<table><thead><tr>' + "".join(f'<th scope="col">{escape(h)}</th>' for h in heads)
            + f"</tr></thead><tbody>{body}</tbody></table>")


def untracked(weeks, channels):
    """Channels that spent money before anyone checked the tracking."""
    found = []
    for channel in channels:
        checked = channel.get("tracking_checked_on")
        spent = [w["week_ending"] for w in weeks for r in w["channels"] if r["name"] == channel["name"] and r["spend"]]
        if spent and (not is_date(checked) or checked > spent[0]):
            found.append(channel["name"])
    return found


def build(folder, today=None):
    about, today = company.load(folder), company.today_for(folder, today)
    channels = company.load_channels(folder)
    steps, sign = about["funnel"], escape(about["currency"])
    weeks = load_weeks(folder, steps, {channel["name"] for channel in channels}, today)
    entries = changelog.load(folder)
    week, before = weeks[-1], weeks[-2] if len(weeks) > 1 else None
    first, last = steps[-2], steps[-1]
    due = changelog.due(entries, today)
    running = sorted((e for e in entries if e["status"] == "open" and e not in due), key=lambda e: e["check_on"])
    closed = changelog.newest_first([e for e in entries if e["status"] == "closed"], "closed_on")

    alerts = ""
    if about.get("made_up"):
        alerts += '<p class="alert">This company and every number on this page are made up.</p>'
    for name in untracked(weeks, channels):
        alerts += f'<p class="alert bad">{escape(name)} has spent money with no tracking check first.</p>'

    parts = [
        section("Changes to check now", change_cards(due, lambda e: late(e, today)) if due
                else '<p class="empty">Nothing is due.</p>', kind="due"),
        section("The week", tiles(week, before, first, last, sign)),
        '<div class="pair">',
        section("Funnel", funnel(week, steps), "What happened this week. These are not the same people at each step."),
        section("Trend", trend(weeks[-WEEKS_SHOWN:], first) + trend(weeks[-WEEKS_SHOWN:], last)),
        "</div>",
        section("Channels", channel_table(week, channels, steps, sign)),
        section("What we learned", lesson_cards(closed) if closed
                else '<p class="empty">No change has been closed yet.</p>'),
        section("Still running", change_cards(running, lambda e: f"check on {e['check_on']}") if running
                else '<p class="empty">Nothing else is running.</p>'),
    ]
    name = escape(about["name"])
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{name}: weekly review</title>\n<style>\n{CSS}</style>\n</head>\n<body>\n"
            f'<header><h1>{name}</h1><p>{escape(about.get("what", ""))}</p>'
            f'<p class="when">Weekly review on {escape(today)}, for the week ending {week["week_ending"]}</p></header>\n'
            f"<main>\n{alerts}\n" + "\n".join(parts) + "\n</main>\n</body>\n</html>\n")
