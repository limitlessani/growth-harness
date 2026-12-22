# Add a channel

Work through the steps in order. Each one leaves something behind that the next one needs.

## 1. Brief

Copy `playbooks/channel-brief.md` to `<company>/channels/<channel>.md` and fill it in. Add the channel to `channels.json` with the stage `researching`.

An agent can do the research. It should give a source for every number, and say so when it is guessing.

## 2. Tools

List how you will get numbers out, put ads in, and change or stop them. For each one, write whether an agent can use it directly (an API, a command, a connected tool) or a person has to click. Try each tool once with something harmless before you rely on it.

Start agents with read access. Give write access later, for the actions you need.

## 3. Tracking, before any money

- Give every link its own label, so an order can be traced to the channel and the ad.
- Place one test order through each link. See it arrive in your numbers under the right name.
- Check that your own test orders can be left out.
- Write the date in `tracking_checked_on` in `channels.json`.

The dashboard shows a warning for any channel that spent money in a week that ended before that date. It cannot see single days.

## 4. Test plan

Write down, in the brief:

- one question the test should answer
- the most you will spend, and for how long
- the result you expect, as a number
- the result that would make you stop
- the day you will look

Pick a number further down than clicks. If you can, use one that shows people came back.

## 5. Approval

Turn the plan into a change entry (`starter/change.json`). Show it to an approver with the brief and the ads. After a yes, add it to the log, then launch, and set the stage to `testing`.

If the channel needs new ads, run a campaign round between steps 4 and 5.

## 6. After the check date

Close the change with what happened. Then set the stage to `running` or `stopped`. Leave stopped channels in the list, so nobody has to ask again why you are not there.
