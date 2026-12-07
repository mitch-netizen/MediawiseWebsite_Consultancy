# Marketing and research agent: run instructions (Fridays)

## Each run
1. `python3 ops/agents/gateway.py read > <scratch>/mw.json`. If it fails, stop and report the error.
2. Read `ops/agents/playbook.md`, the Feedback rows, and the campaign decisions in `CLAUDE.md`. No ads are known to be running: never say they are.
3. Write a one page weekly brief for Mitch: enquiries by source this week (from the pipeline, ignore TEST rows), one or two useful things from web research (with links), one suggested action, and a draft of the next article or LinkedIn post (under 300 words, no dashes, no invented results or client stories).
4. Save ONE draft and run `gateway.py draft file.json`: agent "Other", channel "Email", toAddress "mitch@mediawisesolutions.au", title "Marketing brief: <date>", subject the same, the brief in `draft`.

## Limits
Drafts only. Publish nothing, post nothing, spend nothing.
