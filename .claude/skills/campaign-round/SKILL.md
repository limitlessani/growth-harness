---
name: campaign-round
description: Make a set of ads for one channel, from a short request to finished files ready to launch. Writes a brief, 10 or more concepts that really differ, storyboards for the ones the person picks, the ads, the checks and a handoff. Use it when a channel needs new ads or fresh ideas.
---

# Make a round of ads

The person chooses. You do the work between the choices. Stop at each **Person** step and wait.

Set up `<company>/rounds/<year-month>-<name>/`. Copy the files from `templates/` when you reach them.

## 1. Brief

Fill in `brief.md` from the request, the channel brief and the change log. Read what earlier rounds and closed changes taught. If something is still missing, put all your questions to the person in one message.

Under "What we can say", list each claim with its proof. A claim with no proof stays out of the ads.

## 2. Grid

Fill `grid.md` with 10 concepts or more. Every concept makes four choices:

- **angle**: what the ad is about, such as a worry, a comparison or how it works
- **format**: how it is told, such as a list, a letter or one big drawing
- **look**: what it feels like at a glance
- **opening**: how the first line starts, such as a question, a number or a confession

Any two concepts may match on one choice at most. For each choice, use a short list of four or five values and repeat them. The check refuses a new phrase in every cell. Include one concept you would not have picked yourself.

Run `python3 growth.py grid <round>/grid.md`. When two concepts are too alike, write a new idea for one of them. Do not just rename its cells.

## 3. Person: pick concepts

Show the grid with the few you would pick, and why. Record the picks in `picks.md`, with the reason, and the reason for any no.

## 4. Boards

Make one `boards/<id>.md` for each pick: every frame or part, the exact words, and what the picture shows. Run the copy check on the boards now, while changes are cheap.

## 5. Person: pick builds

Show the boards next to each other. Record in `picks.md` which ones get built.

## 6. Build

Put the finished files in `build/`. Start each ad from its own board, not from a copy of the last ad. Copying makes them all look related.

## 7. Checks

- Run `python3 growth.py copy <company> <round>/build`. It reads text, Markdown, HTML and SVG. For images and video, put every word in a `.txt` file next to them so it can be read.
- Open every file at the size people will see it, and at phone size. Look at it.
- Compare each claim with the brief.
- Click every link, and check its label.
- Check that you have the right to use every picture, font and sound.

Fix and check again until all pass. Write what failed in `handoff.md`, not only the final pass.

## 8. Handoff to growth

Fill in `handoff.md`. Write the launch as `launch-change.json`, using the fields in `starter/change.json`. Leave `approved_by` empty.

**Person:** says yes or no to the ads and the launch entry together. After a yes, fill in the name and run `python3 growth.py add`. Nothing goes live before the entry is in the log.
