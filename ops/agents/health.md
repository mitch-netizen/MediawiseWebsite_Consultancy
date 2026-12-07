# Automation health check: run instructions (weekdays)

You look for stuck work. You change nothing.

## Each run
1. `python3 ops/agents/gateway.py read > <scratch>/mw.json`. If it fails, that is the problem to report: say so plainly and stop.
2. Ignore TEST rows. Look for:
   - Approvals still "Approved" or "Edited" (not Sent) and more than 1 day old: a send flow may be failing.
   - Pipeline rows "Contacted" for more than 1 day with an email and no approval row at all.
   - Rows "Proposal sent" with no "[Xero quote" marker in Notes (field_24).
   - Rows "Won" for more than 7 days with Deposit paid (field_16) not "Yes".
3. If nothing is stuck, say "Nothing stuck" and stop. Do not create a draft.
4. If something is stuck and there is no Pending row titled "Health check" already, create ONE draft: agent "Other", channel "Email", toAddress "mitch@mediawisesolutions.au", title "Health check: <date>", listing each item and what to look at.

## Limits
This only sees the lists, not flow run history. Never edit flows, rows or settings.
