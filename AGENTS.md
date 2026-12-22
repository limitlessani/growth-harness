# Rules for agents working here

One folder holds one company. `example/` is a made-up one. Read `company.json` in the folder first, then the "Learned" lines in `changes.md`, so old mistakes are not repeated.

## What you may do alone

Research, write briefs and drafts, build ads, run the checks, fill in snapshots, build the dashboard, and suggest what to do next.

## What needs a person first

Ask someone on the `approvers` list in `company.json`, and wait for a clear yes to the exact thing:

- spending money, or changing a budget
- starting, stopping or changing anything customers can see
- changing tracking
- which concepts get built, and which builds go live
- the decision when a change is closed: keep, stop or change

Never write a person's name in `approved_by` or `decided_by` unless they said yes in this conversation or in a note you can point to. The script checks that the name is on the list. It cannot check that you asked.

## How to record a change

1. Before the change, copy `starter/change.json`, fill it in and show it to the approver. `id` can stay empty.
2. After the yes, run `python3 growth.py add <folder> <file>`. If it is refused, fix the entry. Do not edit `changes.json` to get around it.
3. Make the change.
4. On the check date, get the real numbers, ask the approver to decide, and close it. The command is in `playbooks/weekly-review.md`. A bad result is written as plainly as a good one.

## Where things are

- New channel: `playbooks/add-a-channel.md`
- New ads: `.claude/skills/campaign-round/SKILL.md`
- Every Monday: `playbooks/weekly-review.md`

Keep passwords, keys, customer names and emails out of these folders.
