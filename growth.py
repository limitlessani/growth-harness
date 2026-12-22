#!/usr/bin/env python3
"""Run growth from one folder per company. Python 3.9 or newer, nothing to install.

  new    start a folder for your company
  grid   check that a concept grid holds different ideas
  copy   check ad copy against your word list
  add    add an approved change to the log
  due    list changes whose check date has come
  close  record what happened and what was decided
  log    write the log as a page you can read (changes.md)
  dash   build the weekly review page (dashboard.html)
"""
import argparse
import shutil
import sys
from pathlib import Path

from harness import changelog, company, dashboard, grid, wordcheck
from harness.company import Refused

STARTER = Path(__file__).resolve().parent / "starter"
FORMS = ("change.json", "snapshot.json")  # blank forms, copied when needed


def new(args):
    folder = Path(args.folder)
    if folder.exists():
        raise Refused(f"{folder} already exists. Pick a new name")
    shutil.copytree(STARTER, folder, ignore=shutil.ignore_patterns(*FORMS))
    for name in ("snapshots", "channels", "rounds"):
        (folder / name).mkdir()
    print(f"Made {folder}. Start with company.json, then follow playbooks/add-a-channel.md")


def check_grid(args):
    problems = grid.check(args.file)
    if problems:
        raise Refused("This grid is not ready:", problems)
    print(f"Grid is ready: {len(grid.read(args.file))} concepts, "
          f"and no two match on more than {grid.MOST_SHARED} of {len(grid.AXES)} choices")


def check_copy(args):
    result = wordcheck.check(Path(args.folder) / "words.json", args.files)
    for hit in result.hits:
        print(f'{hit.level.upper():8} {hit.file}:{hit.line}  "{hit.found}"  {hit.instead}')
    for path in result.not_read:
        print(f"NOT READ {path}  a person has to look at this one")
    print(f"{len(result.files)} file(s) read. " + ("Copy check failed" if result.failed else "Copy check passed"))
    return 1 if result.failed else 0


def add(args):
    entry = changelog.add(args.folder, company.read_json(args.file))
    print(f"Added {entry['id']}. Check it on {entry['check_on']}")


def due(args):
    today = company.today_for(args.folder, args.today)
    entries = changelog.due(changelog.load(args.folder), today)
    print(f"{len(entries)} change(s) to check on {today}" if entries else f"Nothing is due on {today}")
    for e in entries:
        print(f"\n{e['id']}  ({dashboard.late(e, today)})\n  What:     {e['what']}\n  Expected: {e['expected']}")


def close(args):
    entry = changelog.close(args.folder, args.id, company.today_for(args.folder, args.today), args.actual,
                            args.decision, args.learned, args.by, args.early)
    print(f"Closed {entry['id']}: {entry['decision']}")


def write_log(args):
    path = Path(args.folder) / "changes.md"
    company.write_text(path, changelog.render(args.folder))
    print(f"Wrote {path}")


def dash(args):
    path = Path(args.folder) / "dashboard.html"
    company.write_text(path, dashboard.build(args.folder, args.today))
    print(f"Wrote {path}. Open it in a browser")


def parser():
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = top.add_subparsers(dest="command", required=True, metavar="command")

    def command(name, run, *arguments):
        sub = commands.add_parser(name)
        sub.set_defaults(run=run)
        for argument in arguments:
            sub.add_argument(argument)
        return sub

    command("new", new, "folder")
    command("grid", check_grid, "file")
    command("copy", check_copy, "folder").add_argument("files", nargs="+")
    command("add", add, "folder", "file")
    command("log", write_log, "folder")
    for name, run in (("due", due), ("dash", dash)):
        command(name, run, "folder").add_argument("--today", help="a date like 2031-04-07")
    sub = command("close", close, "folder", "id")
    sub.add_argument("--actual", required=True, help="what happened, with the number")
    sub.add_argument("--decision", required=True, choices=changelog.DECISIONS)
    sub.add_argument("--learned", required=True)
    sub.add_argument("--by", required=True, help="who decided")
    sub.add_argument("--early", help="why you are closing before the check date")
    sub.add_argument("--today", help="a date like 2031-04-07")
    return top


def main():
    args = parser().parse_args()
    try:
        return args.run(args) or 0
    except Refused as refused:
        print(refused, file=sys.stderr)
    except UnicodeError as error:
        print(f"A file holds text I cannot read or write. Save it as UTF-8. ({error.reason})", file=sys.stderr)
    except OSError as error:
        print(f"Could not use {error.filename}: {error.strerror}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
