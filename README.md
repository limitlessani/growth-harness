# Growth harness

I built this so one person can run growth for a company with agents doing most of the work. The agents research, write, build and measure. A person approves anything that spends money or that customers can see. Every change is written down with what I expect to happen, and later with what did happen.

It is plain Python and plain files. There is nothing to install.

## The loop

| Step | What the agent does | What the person does | Where |
|---|---|---|---|
| 1. Channel | Researches it, tries the tools, sets up tracking, writes a test plan | Approves the plan and the money | [Playbook](playbooks/add-a-channel.md) |
| 2. Ads | Writes 10 or more concepts that really differ, then builds and checks the picked ones | Picks the concepts, then the builds | [Skill](.claude/skills/campaign-round/SKILL.md) |
| 3. Change log | Records why, the expected result and a check date | Approves it by name | [Example log](example/changes.md) |
| 4. Weekly review | Fills in the numbers and builds the page | Decides: keep, stop or change | [Playbook](playbooks/weekly-review.md) |

What we learn in step 4 is read at the start of the next step 1 or 2.

## See it run

You need Python 3.9 or newer.

```
python3 growth.py due example
python3 growth.py dash example
```

The first command lists the changes to check today. The second writes `example/dashboard.html`. Open it in a browser:

![The weekly review page for the made-up company](docs/dashboard.png)

`example/` is a made-up bread company with made-up numbers. [Its README](example/README.md) walks through one full loop. An ad test works. Then a half price code brings more orders, but few of those people come back, so it is stopped.

## The rules the scripts hold

Try to log a change with nothing filled in. It is refused, and you see why:

```
python3 growth.py add example starter/change.json
```

- A change needs an expected result, a check date, and an approver who is on the company's list.
- It cannot be closed before its check date without a reason, or closed at all without a result written down.
- Two ad concepts may match on one of four choices at most: angle, format, look and opening.
- Ad copy fails if it uses a word from the company's own "never" list.
- The weekly page warns you if a channel spent money before its tracking was checked.

```
python3 growth.py grid example/rounds/2031-02-newsletter-ads/grid.md
python3 growth.py copy example example/rounds/2031-02-newsletter-ads/build
```

## Use it for your own project

```
python3 growth.py new my-project
```

1. Fill in `company.json`: who can approve, and the steps of your funnel. The last step should show that people came back.
2. Put the words you never want in your ads in `words.json`. List each form of a word, because only whole words match.
3. Follow [the channel playbook](playbooks/add-a-channel.md) for your first channel.
4. Each week, follow [the weekly review](playbooks/weekly-review.md). It has the command to close a change with its result.

Keep your copy in a private repo once it holds real numbers.

You can do every step by hand. To use agents, start them in this folder. The rules for them are in [AGENTS.md](AGENTS.md). In Claude Code, `/campaign-round` starts step 2.

## What it does not do

- It does not connect to ad accounts. You or your agent bring the numbers in as one small file a week.
- It checks that an approver's name is on the list. It cannot prove that the person said yes, or that a date given with `--today` is true.
- It checks that an expected result is written down, not that it is a good one. Ask for a number.
- It does not tell you if a result is statistically sound. Small tests stay small, and the log should say so.

## Tests

```
python3 -m unittest
```

## License

[PolyForm Noncommercial 1.0.0](LICENSE). You can read, use, change and share this for personal and other noncommercial work. Business use needs my written permission, with one exception: you may run it at work to evaluate it or to review my work.
