# =====================================================================================================
# TEXT ALERTS (29 Dec): F20 Text Mitch, F21 SMS replies, F22 Morning text.
# Run by build.py with --xero, after xero_flows.py and before solution.py, so all three go in the solution.
# They use the Mobile Message SMS custom connector (MM, sender MM_SENDER) that F13 and F15 already use.
#
# F20 is a child flow. Other flows call it with text_mitch() (build.py). It answers at once, so the caller never waits,
#     holds non urgent texts between 9 pm and 7 am Brisbane, then texts MITCH_MOBILE.
# F21 takes inbound SMS from the Cloudflare Pages Function functions/api/sms-inbound.ts, which checks Mobile Message's
#     webhook signature first. Mitch's YES or NO approves or rejects a Pending draft; a lead's reply goes onto their
#     pipeline row and is texted to Mitch. F21's trigger URL is a secret: Cloudflare variable SMS_INBOUND_FLOW_URL.
# F22 weekdays 7:30 am: how many drafts wait in Approvals. Mondays it also checks the SMS credit.
# No flow here texts a client. Client texts still go through Approvals and F13.
# =====================================================================================================

LOW_CREDIT = 50   # F22 texts Mitch on Mondays when the Mobile Message balance is below this many credits

def _mm_send(to_expr, msg_expr, ref_expr, idem_expr, after):
    """One SendSms through the Mobile Message connector. Expressions without the leading @. No retry, so nothing sends twice."""
    m = {"to": "@{" + to_expr + "}", "message": "@{" + msg_expr + "}", "custom_ref": "@{" + ref_expr + "}"}
    if MM_SENDER:
        m["sender"] = MM_SENDER
    a = conn(MM, "SendSms", {"Idempotency-Key": "@{" + idem_expr + "}", "body/messages": [m]}, after)
    a["inputs"]["retryPolicy"] = {"type": "none"}
    return a

# ---------------- F20 Text Mitch (child flow) ----------------
IN = "triggerBody()"
LOCAL = f"convertFromUtc(utcNow(),'{TZ}')"
HOUR = f"int(formatDateTime({LOCAL},'HH'))"
MSG19 = f"substring(coalesce({IN}?['text'],''),0,min(length(coalesce({IN}?['text'],'')),300))"
f19 = {
    "Respond_to_the_caller": {"type": "Response", "kind": "PowerApp", "runAfter": {},
        "inputs": {"statusCode": 200, "body": {"queued": "yes"},
                   "schema": {"type": "object", "properties": {"queued": {"title": "queued", "type": "string", "x-ms-dynamically-added": True}}}}},
    "If_quiet_hours": {"type": "If", "runAfter": {"Respond_to_the_caller": ["Succeeded"]},
        "expression": {"and": [{"equals": [f"@coalesce({IN}?['boolean'],false)", False]},
                               {"or": [{"greaterOrEquals": [f"@{HOUR}", 21]}, {"less": [f"@{HOUR}", 7]}]}]},
        "actions": {"Wait_until_7am": {"type": "Wait", "runAfter": {}, "inputs": {"until": {"timestamp":
            f"@{{convertToUtc(concat(formatDateTime(if(greaterOrEquals({HOUR},21),addDays({LOCAL},1),{LOCAL}),'yyyy-MM-dd'),'T07:00:00'),'{TZ}')}}"}}}},
        "else": {"actions": {}}},
    "Send_text": _mm_send(f"'{MITCH_MOBILE}'", MSG19, f"coalesce({IN}?['text_1'],'alert')", "concat('f19-',workflow()?['run']?['name'])",
                          {"If_quiet_hours": ["Succeeded"]}),
}
package("xero/F20_Mediawise_Text_Mitch.zip", F20_NAME, "Child flow: texts Mitch (holds non urgent texts 9 pm to 7 am). Called by F3, F7, F13, F14, F15, F16, F21, F22",
        {"manual": {"type": "Request", "kind": "Button", "inputs": {"schema": {"type": "object", "properties": {
            "text": {"title": "Message", "type": "string", "x-ms-dynamically-added": True, "description": "What the text says", "x-ms-content-hint": "TEXT"},
            "text_1": {"title": "Ref", "type": "string", "x-ms-dynamically-added": True, "description": "approve-<Approvals ID>, or alert", "x-ms-content-hint": "TEXT"},
            "boolean": {"title": "Urgent", "type": "boolean", "x-ms-dynamically-added": True, "description": "Send even at night", "x-ms-content-hint": "BOOLEAN"}},
            "required": ["text", "text_1", "boolean"]}}}},
        f19, [MM])

# ---------------- F21 SMS replies (HTTP, from functions/api/sms-inbound.ts) ----------------
B = "triggerBody()"
def _au614(x):
    """Any Australian mobile written as 0412..., +61412..., 61412... or with spaces, as 61412345678."""
    d = f"replace(replace(replace(replace(replace(string(coalesce({x},'')),' ',''),'-',''),'(',''),')',''),'+','')"
    return f"if(startsWith({d},'0'),concat('61',substring({d},1)),{d})"
def _digits_only(x):
    e = f"string({x})"
    for ch in "0123456789":
        e = f"replace({e},'{ch}','')"
    return f"and(not(empty(string({x}))),empty({e}))"
FROM20 = "outputs('From_number')"
MSG20 = f"trim(string(coalesce({B}?['message'],'')))"
WORDS = f"split({MSG20},' ')"
WORD1 = f"toUpper(replace(replace(replace(first({WORDS}),'.',''),'!',''),',',''))"
REF21 = f"string(coalesce({B}?['original_custom_ref'],''))"
DRAFT_ID = "outputs('Draft_id')"
DRAFT = "body('Get_draft')"
# SharePoint REST (odata=nometadata) returns a Choice column as plain text, so no ?['Value'] here: selecting a property of a string fails the run.
D_STATUS = f"string(coalesce({DRAFT}?['Status'],''))"
D_CLIENT = f"coalesce({DRAFT}?['Client'],'that client')"
NOW_LOCAL = f"formatDateTime(convertFromUtc(utcNow(),'{TZ}'),'d MMM h:mm tt')"
IS_STOP = f"or(equals(string(coalesce({B}?['type'],'')),'unsubscribe'),equals({WORD1},'STOP'))"
SMS_REPLY_ROW = "first(body('Find_lead_by_mobile'))"

f20 = {
    "From_number": {"type": "Compose", "runAfter": {}, "inputs": "@" + _au614(f"coalesce({B}?['sender'],{B}?['from'])")},
    "First_word": {"type": "Compose", "runAfter": {"From_number": ["Succeeded"]}, "inputs": "@" + WORD1},
    # The draft number: "YES 42" wins, otherwise the approve-<ID> ref of the text being answered (Mobile Message matches replies to the latest text sent to that number).
    "Draft_id": {"type": "Compose", "runAfter": {"First_word": ["Succeeded"]},
        "inputs": f"@if(and(greater(length({WORDS}),1),{_digits_only('last(' + WORDS + ')')}),last({WORDS}),if(startsWith({REF21},'approve-'),substring({REF21},8),''))"},
}
_approve = team_item(DRAFT_ID, "{\"Status\":\"Approved\"}", {})
_reject = team_item(DRAFT_ID, "{\"Status\":\"Rejected\",\"RejectReason\":\"Rejected by text\"}", {})
mitch_actions = {
    "If_draft_known": {"type": "If", "runAfter": {}, "expression": {"equals": [f"@{_digits_only(DRAFT_ID)}", True]},
        "actions": {
            "Get_draft": sp_get(f"_api/web/lists/getbytitle('{APPROVALS}')/items(@{{{DRAFT_ID}}})?$select=Id,Client,Status,Channel", {}, JOBS_SITE),
            "Draft_not_found": text_mitch(f"concat('I could not find draft ',{DRAFT_ID},' in Approvals.')", {"Get_draft": ["Failed"]}, urgent=True),
            "If_pending": {"type": "If", "runAfter": {"Get_draft": ["Succeeded"]}, "expression": {"equals": [f"@{D_STATUS}", "Pending"]},
                "actions": {"By_answer": {"type": "Switch", "runAfter": {}, "expression": "@outputs('First_word')",
                    "cases": {
                        "Yes": {"case": "YES", "actions": {"Approve_draft": _approve,
                            "Approved_text": text_mitch(f"concat('Approved: draft ',{DRAFT_ID},' for ',{D_CLIENT},'. It goes out within a couple of minutes.')", {"Approve_draft": ["Succeeded"]}, urgent=True),
                            "Approve_failed_text": text_mitch(f"concat('Could not approve draft ',{DRAFT_ID},'. Approve it in the Approvals list.')", {"Approve_draft": ["Failed", "TimedOut"]}, urgent=True)}},
                        "Yes_Y": {"case": "Y", "actions": {"Approve_draft_y": {**_approve},
                            "Approved_text_y": text_mitch(f"concat('Approved: draft ',{DRAFT_ID},' for ',{D_CLIENT},'. It goes out within a couple of minutes.')", {"Approve_draft_y": ["Succeeded"]}, urgent=True)}},
                        "No": {"case": "NO", "actions": {"Reject_draft": _reject,
                            "Rejected_text": text_mitch(f"concat('Binned: draft ',{DRAFT_ID},' for ',{D_CLIENT},'. Nothing was sent.')", {"Reject_draft": ["Succeeded"]}, urgent=True)}},
                        "No_N": {"case": "N", "actions": {"Reject_draft_n": {**_reject},
                            "Rejected_text_n": text_mitch(f"concat('Binned: draft ',{DRAFT_ID},' for ',{D_CLIENT},'. Nothing was sent.')", {"Reject_draft_n": ["Succeeded"]}, urgent=True)}},
                    },
                    "default": {"actions": {"Unclear_text": text_mitch(f"concat('Reply YES to send draft ',{DRAFT_ID},' or NO to bin it. To change it, edit it in Approvals.')", {}, urgent=True)}}}},
                "else": {"actions": {"Not_pending_text": text_mitch(f"concat('Draft ',{DRAFT_ID},' for ',{D_CLIENT},' is already ',{D_STATUS},', so I left it.')", {}, urgent=True)}}},
        },
        "else": {"actions": {"No_draft_text": text_mitch("'I could not tell which draft that was. Reply YES or NO with the draft number, for example YES 42.'", {}, urgent=True)}}},
}
# A reply from anyone else: note it on their pipeline row (matched by mobile), mark STOP as an opt out, tell Mitch.
other_actions = column_map_actions({})
other_actions["Find_lead_by_mobile"] = {"type": "Query", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
    "where": f"@and(not(empty({C('item()', 'Mobile')})),equals({_au614(C('item()', 'Mobile'))},{FROM20}))"}}
_note20 = f"concat(coalesce({C(SMS_REPLY_ROW, 'Notes')},''),{NL},'[SMS reply ',{NOW_LOCAL},'] ',{MSG20})"
_reply_pairs = [("Notes", _note20)]
_r_acts, _r_last, _r_body = safe_fields("Reply", _reply_pairs + [("SMS opt out", f"if({IS_STOP},'Yes',coalesce({C(SMS_REPLY_ROW, 'SMS opt out')},''))")], {})
_r_acts["Reply_save"] = sp_update(f"{SMS_REPLY_ROW}?['ID']", _r_body, {_r_last: ["Succeeded"]})
other_actions["If_lead_found"] = {"type": "If", "runAfter": {"Find_lead_by_mobile": ["Succeeded"]}, "expression": {"greater": ["@length(body('Find_lead_by_mobile'))", 0]},
    "actions": {**_r_acts,
        "Reply_text": text_mitch(f"concat('Text from ',coalesce({C(SMS_REPLY_ROW, 'Contact name')},''),' (',coalesce({SMS_REPLY_ROW}?['Title'],''),'): ',{MSG20},if({IS_STOP},' (they opted out of texts)',''))", {"Reply_save": ["Succeeded", "Failed"]}),
        "Reply_teams": teams(f"<p><b>Text from @{{{SMS_REPLY_ROW}?['Title']}}:</b> @{{{MSG20}}}</p><p>Added to the Notes on their pipeline row.@{{if({IS_STOP},' They opted out of texts.','')}}</p>", {"Reply_save": ["Succeeded", "Failed"]}),
        "Log_reply": log_hubspot(C(SMS_REPLY_ROW, 'Email'), FROM20, C(SMS_REPLY_ROW, 'Contact name'), f"{SMS_REPLY_ROW}?['Title']", "'sms_in'", "''", MSG20, "''", {"Reply_save": ["Succeeded", "Failed"]})},
    "else": {"actions": {"Unknown_text": text_mitch(f"concat('Text from ',{FROM20},' (not in the pipeline): ',{MSG20})", {})}}}
f20.update({
    "If_from_Mitch": {"type": "If", "runAfter": {"Draft_id": ["Succeeded"]}, "expression": {"equals": [f"@{FROM20}", MITCH_MOBILE]},
        "actions": mitch_actions, "else": {"actions": other_actions}},
})
package("xero/F21_Mediawise_SMS_replies.zip", "F21 Mediawise SMS replies", "HTTP trigger for inbound SMS (from functions/api/sms-inbound.ts): Mitch's YES or NO approves or rejects a draft; a lead's reply goes on their pipeline row and to Mitch",
        # One run at a time, so two replies from the same lead can't both rewrite Notes from the same read.
        {"manual": {"type": "Request", "kind": "Http", "runtimeConfiguration": {"concurrency": {"runs": 1}}, "inputs": {"method": "POST"}}}, f20, [SP, TM])

# ---------------- F22 Morning text (weekdays 7:30 am) ----------------
OLDEST = "first(body('Get_pending')?['value'])"
f21 = {
    "Get_pending": sp_get(f"_api/web/lists/getbytitle('{APPROVALS}')/items?$select=Id,Client,Created&$filter=Status eq 'Pending'&$orderby=Created asc&$top=500", {}, JOBS_SITE),
    "If_drafts_waiting": {"type": "If", "runAfter": {"Get_pending": ["Succeeded"]}, "expression": {"greater": ["@length(body('Get_pending')?['value'])", 0]},
        "actions": {"Waiting_text": text_mitch(f"concat(string(length(body('Get_pending')?['value'])),' draft(s) waiting in Approvals. Oldest: draft ',string({OLDEST}?['Id']),' for ',coalesce({OLDEST}?['Client'],''),', ',string(div(sub(ticks(utcNow()),ticks({OLDEST}?['Created'])),36000000000)),' hours old.')", {})},
        "else": {"actions": {}}},
    "If_Monday": {"type": "If", "runAfter": {"If_drafts_waiting": ["Succeeded", "Failed", "Skipped"]}, "expression": {"equals": [f"@dayOfWeek({LOCAL})", 1]},
        "actions": {
            "Get_account": conn(MM, "GetAccount", {}, {}),
            "If_credit_low": {"type": "If", "runAfter": {"Get_account": ["Succeeded"]},
                "expression": {"less": ["@int(coalesce(body('Get_account')?['credit_balance'],0))", LOW_CREDIT]},
                "actions": {"Credit_text": text_mitch("concat('Mobile Message credit is down to ',string(body('Get_account')?['credit_balance']),'. Top up so texts keep going.')", {})},
                "else": {"actions": {}}},
        }, "else": {"actions": {}}},
}
package("xero/F22_Mediawise_Morning_text.zip", "F22 Mediawise Morning text", "Weekdays 7:30 am: texts Mitch how many drafts wait in Approvals; Mondays also checks the Mobile Message credit",
        {"Recurrence": {"type": "Recurrence", "recurrence": {"frequency": "Week", "interval": 1, "schedule": {"weekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "hours": ["7"], "minutes": [30]}, "timeZone": TZ}}},
        f21, [SP, MM])
