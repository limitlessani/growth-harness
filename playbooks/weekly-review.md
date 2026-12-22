# Weekly review

Plan for about half an hour, on the same day each week. An agent does steps 1 to 3. A person does step 4.

1. **Snapshot.** Copy `starter/snapshot.json` to `<company>/snapshots/<week ending>.json`. Fill in one row for each channel, with numbers for the full week. Use 0 when the number is zero. If you do not have a number, go and find it, because a blank is refused. Never change an old snapshot to make a week look better.
2. **What is due.** Run `python3 growth.py due <company>`. For each change, get the real result and set it next to what was expected. Say if the numbers are small, or if something else changed in the same weeks.
3. **Page.** Run `python3 growth.py log <company>` and `python3 growth.py dash <company>`, then open `dashboard.html`.
4. **Decide.** For each change that is due, the person picks keep, stop or change. Close it with one sentence on what you learned:

   ```
   python3 growth.py close <company> <id> --actual "9 orders, not 20" --decision stop --learned "Nobody reads the back page" --by "Your name"
   ```

   `due` prints the id. To close before the check date, add `--early` and the reason. If the decision leads to a new change, that gets its own entry.
5. **Build the pages again**, so they show the decisions.
