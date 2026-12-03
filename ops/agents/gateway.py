#!/usr/bin/env python3
"""Talks to flow F12 (Agent gateway). The flow's URL is a secret: it lives in ~/.config/mediawise/f12.url (chmod 600), never in the repo.

  python3 gateway.py read                 prints {pipeline, feedback, approvals} as JSON
  python3 gateway.py draft draft.json     creates one Pending row in Mediawise Approvals (nothing is sent until Mitch approves it)

draft.json keys: title, pipelineId, client, agent (Outreach | Discovery prep | Proposal | Onboarding | Go live | Results | Other),
channel (Email | SMS), toAddress, subject, draft, reasoning
"""
import json, os, sys, urllib.request

URL_FILE = os.path.expanduser("~/.config/mediawise/f12.url")
AGENTS = {"Outreach", "Discovery prep", "Proposal", "Onboarding", "Go live", "Results", "Other"}


def post(payload):
    url = open(URL_FILE).read().strip()
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode() or "{}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "read":
        print(json.dumps(post({"action": "read"}), indent=1))
    elif cmd == "draft":
        d = json.load(open(sys.argv[2]))
        assert d.get("agent") in AGENTS, "agent must be one of " + ", ".join(sorted(AGENTS))
        assert d.get("draft") and d.get("title"), "title and draft are required"
        assert d.get("channel", "Email") in ("Email", "SMS")
        if d.get("channel", "Email") == "Email":
            assert "@" in d.get("toAddress", ""), "email drafts need toAddress"
        print(json.dumps(post({"action": "draft", **d})))
    else:
        sys.exit(__doc__)
