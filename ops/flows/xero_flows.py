import re
# =====================================================================================================
# XERO FLOWS (F4, F7, F8). USE THE CUSTOM CONNECTOR "Xero Mediawise" (ops/xero/xero.swagger.json), free Xero plan.
# This file is run by build.py only when you pass --xero. It shares build.py's helpers and settings.
#
# STATUS: written but never imported or run, because the connector is not connected yet.
# Every Xero call uses the connector's "Send an HTTP request to Xero" action (operation id
# send-http-request, parameters xero-tenant-id, body/method, body/uri, body/headers, body/body (confirmed 28 Nov
# from a working action), against the normal Xero Accounting API. No Xero record type names are guessed.
# Two things to confirm on first import (see ops/README.md): the connector id shared_xeroaccountingmagnet,
# and the reply shape (xj() handles the Xero JSON directly or inside a 'body' field).
#
# F5 (Won) is NOT generated. See ops/specs/F5_Won.md.
# =====================================================================================================

XERO_API = "https://api.xero.com/api.xro/2.0"
# A slow run must finish before the next starts, or both would create the same quote or invoice.
ONE_AT_A_TIME = {"runtimeConfiguration": {"concurrency": {"runs": 1}}}
# Shown on every quote as its terms. The client accepts the quote online in Xero. The agreement says electronic acceptance
# (or paying the deposit after receiving the agreement) counts as acceptance, so the filled in Automation Services Agreement
# PDF must be attached to the quote and shown to the client online (Mitch does this when he checks the DRAFT quote).
AGREEMENT_URL = "https://mediawisesolutions.au/terms/"
QUOTE_TERMS = ("By accepting this quote online you agree to the attached Mediawise Solutions Automation Services Agreement and its Schedule 1. "
               "Prices are in AUD and GST is added. The deposit secures your start date and the balance is due on go live. Invoices are due in 7 days. "
               "General terms: " + AGREEMENT_URL)
QUOTE_STATUS = "SENT"    # 5 Dec: the client accepts on our own page (ACCEPT_URL), which then marks this quote ACCEPTED. Xero never emails the quote.
ACCEPT_URL = "https://mediawisesolutions.au/agreement/"


XERO_OPS = {("GET", "/Contacts"): "GetContacts", ("POST", "/Contacts"): "CreateContacts", ("POST", "/Quotes"): "CreateQuotes",
            ("GET", "/Invoices"): "GetInvoices", ("GET", "/Quotes"): "GetQuotes", ("POST", "/Invoices"): "CreateInvoices"}


def xr(method, uri, body, after, retry=False):
    """One Xero API call through the custom connector "Xero Mediawise" (ops/xero/xero.swagger.json)."""
    p = {"xero-tenant-id": XERO_TENANT_ID}
    raw = uri[1:] if uri.startswith("@") else "'" + uri + "'"
    if "/Email" in raw:
        op = "EmailInvoice"
        m = re.search(r"concat\('/Invoices/',(.*),'/Email'\)$", raw)
        p["InvoiceID"] = "@" + m.group(1)
    else:
        path = uri if not uri.startswith("@") else "/" + re.search(r"concat\('/(\w+)", uri).group(1)
        path = path.split("?")[0]
        op = XERO_OPS[(method, path)]
        if "?where=" in uri:   # contact lookup: the where text is built by the caller
            p["where"] = "@" + re.search(r"encodeUriComponent\((.*)\)\)$", raw).group(1) if uri.startswith("@") else None
        if "Quotes?status" in uri:
            p["Status"] = "ACCEPTED"
        if "Invoices?where" in uri:
            p["where"] = 'Status=="PAID" AND Type=="ACCREC"'
            p["order"] = "UpdatedDateUTC DESC"
    if body is not None:
        p["body"] = body[len("@string("):-1] if body.startswith("@string(") else body
        p["body"] = "@" + p["body"] if not p["body"].startswith("@") else p["body"]
    p = {k: v for k, v in p.items() if v is not None}
    action = conn(XR, op, p, after)
    if not retry:
        # Fail fast so the run history shows why. A retried POST could also create a second quote or invoice.
        action["inputs"]["retryPolicy"] = {"type": "none"}
    return action


def xj(name):
    """Parsed JSON reply of a Xero action (an empty object when there is no reply).
    Works whether the connector returns the Xero JSON directly or wrapped in a 'body' field (text or object)."""
    return f"json(string(coalesce(body('{name}')?['body'],body('{name}'),json('{{}}'))))"


def text_mitch_direct(message, after):
    """Text Mitch straight through the Mobile Message connector, for flows outside the solution's fixed ids (F15). No quiet hours."""
    m = {"to": MITCH_MOBILE, "message": "@{" + message + "}", "custom_ref": "alert"}
    if MM_SENDER:
        m["sender"] = MM_SENDER
    a = conn(MM, "SendSms", {"body/messages": [m]}, after)
    a["inputs"]["retryPolicy"] = {"type": "none"}
    return a


def xero_contact_actions(prefix, name_expr, email_expr, after):
    """Finds the Xero contact by exact name, creates it if missing, leaves the id in variable ContactId."""
    q = f"concat('/Contacts?where=',encodeUriComponent(concat('Name==\"',replace({name_expr},'\"',''),'\"')))"
    return {
        prefix + "_find_contact": xr("GET", "@" + q, None, after),
        prefix + "_reset_id": {"type": "SetVariable", "runAfter": {prefix + "_find_contact": ["Succeeded", "Failed"]},
            "inputs": {"name": "ContactId", "value": f"@coalesce(first(coalesce({xj(prefix + '_find_contact')}?['Contacts'],json('[]')))?['ContactID'],'')"}},
        prefix + "_if_new_contact": {"type": "If", "runAfter": {prefix + "_reset_id": ["Succeeded"]}, "expression": {"equals": ["@variables('ContactId')", ""]},
            "actions": {
                prefix + "_contact_body": {"type": "Compose", "runAfter": {}, "inputs": {"Contacts": [{"Name": f"@{name_expr}", "EmailAddress": f"@coalesce({email_expr},'')"}]}},
                prefix + "_create_contact": xr("POST", "/Contacts", f"@string(outputs('{prefix}_contact_body'))", {prefix + "_contact_body": ["Succeeded"]}),
                prefix + "_set_new_id": {"type": "SetVariable", "runAfter": {prefix + "_create_contact": ["Succeeded"]},
                    "inputs": {"name": "ContactId", "value": f"@coalesce(first(coalesce({xj(prefix + '_create_contact')}?['Contacts'],json('[]')))?['ContactID'],'')"}}},
            "else": {"actions": {}}},
    }


assert XERO_TENANT_ID, "Set XERO_TENANT_ID at the top of build.py before building the Xero flows"

NOTES_OK = f"not(empty({M}?['Notes']))"
acct = {"AccountCode": XERO_ACCOUNT_CODE} if XERO_ACCOUNT_CODE else {}
ID_VAR = {"type": "InitializeVariable", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"variables": [{"name": "ContactId", "type": "string", "value": ""}]}}


def notes_has(item, marker):
    return f"contains(coalesce({C(item, 'Notes')},''),'{marker}')"


# ---------------- F4 Proposal sent ----------------
# Mitch sets Stage to "Proposal sent" and fills Proposal value ex GST. That Stage change is the "button" from
# the blueprint (it avoids a list button trigger whose id could not be verified). Polls every 15 minutes.
P = "items('For_each_quote_to_make')"
f4 = column_map_actions({})
f4["Set_up_contact_id"] = ID_VAR
f4["Quotes_to_make"] = {"type": "Query", "runAfter": {"Set_up_contact_id": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
    "where": f"@and({NOTES_OK},equals({C('item()', 'Stage')},'Proposal sent'),greater(float(coalesce({C('item()', 'Proposal value ex GST')},0)),0),not({notes_has('item()', '[Xero quote created')}))"}}
quote_body = {"Quotes": [{
    "Contact": {"ContactID": "@variables('ContactId')"}, "Date": f"@{today_local}",
    "ExpiryDate": f"@formatDateTime(addDays(convertFromUtc(utcNow(),'{TZ}'),14),'yyyy-MM-dd')",
    "LineAmountTypes": "Exclusive", "Title": "Mediawise Solutions proposal", "Terms": QUOTE_TERMS, "Reference": f"@{P}?['Title']", "Status": QUOTE_STATUS,
    "LineItems": [{"Description": f"@concat('Mediawise Solutions proposal for ',{P}?['Title'])", "Quantity": 1,
                   "UnitAmount": f"@float({C(P, 'Proposal value ex GST')})", "TaxType": "OUTPUT", **acct}]}]}
q_marker = (f"concat(coalesce({C(P, 'Notes')},''),{NL},'[Xero quote created ',{today_local},' ',"
            f"coalesce({xj('Create_quote')}?['Quotes']?[0]?['QuoteNumber'],'no number'),']',{NL},'[Xero quote id ',coalesce({xj('Create_quote')}?['Quotes']?[0]?['QuoteID'],''),']')")
TOKEN = "outputs('Make_accept_token')"
qs_acts, qs_last, qs_body = safe_fields("Quote", [("Agreement status", "'Sent'"), ("Next action date", local_date(2)), ("Notes", q_marker),
    ("Accept token", TOKEN), ("Accept attempts", "'0'"), ("Accept sends", "'0'")], {"Make_accept_token": ["Succeeded"]})
qs_acts["Quote_save"] = sp_update(f"{P}?['ID']", qs_body, {qs_last: ["Succeeded"]})
f4["For_each_quote_to_make"] = {"type": "Foreach", "foreach": "@body('Quotes_to_make')", "runAfter": {"Quotes_to_make": ["Succeeded"]},
    "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
    **xero_contact_actions("Q", f"{P}?['Title']", C(P, "Email"), {}),
    "Quote_body": {"type": "Compose", "runAfter": {"Q_if_new_contact": ["Succeeded"]}, "inputs": quote_body},
    "Create_quote": xr("POST", "/Quotes", "@string(outputs('Quote_body'))", {"Quote_body": ["Succeeded"]}),
    "Quote_failed_alert": teams(f"<p><b>No Xero quote was made for @{{{P}?['Title']}}.</b> The contact lookup or the quote failed. Check the run history, the proposal value and the Xero connection. The flow tries again on its next run.</p>", {"Create_quote": ["Failed", "TimedOut", "Skipped"]}),
    "Make_accept_token": {"type": "Compose", "runAfter": {"Create_quote": ["Succeeded"]}, "inputs": "@replace(concat(guid(),guid()),'-','')"},
    **qs_acts,
    # The proposal email (with the private accept link) goes to Approvals. If there is no mobile, the 2FA code could not be sent, so Mitch is told instead.
    "If_mobile_for_link": {"type": "If", "runAfter": {"Quote_save": ["Succeeded"]}, "expression": {"equals": [f"@empty({C(P, 'Mobile')})", False]},
        "actions": {"Draft_proposal_email": approval(C(P, 'Email'), "'Your Mediawise proposal'",
            f"Hi @{{first(split(coalesce({C(P, 'Contact name')},'there'),' '))}},\n\nThanks for your time. Your proposal is ready:\n\n{ACCEPT_URL}?t=@{{{TOKEN}}}\n\n"
            f"The link is just for you. You can read the proposal there, and accept it with a tick, your name and a 6 digit code I text to your mobile. Once it's accepted, you can pay the deposit on the same screen.\n\n"
            f"Any questions, reply here or call me on 0409 265 711.\n\n{SIG_TXT}",
            f"{P}?['Title']", "Proposal", f"int({P}?['ID'])", "Quote created in Xero. Proposal email with the private accept link (SMS code protected).", {})},
        "else": {"actions": {"No_mobile_alert": teams(f"<p><b>Quote made for @{{{P}?['Title']}} but there is no mobile number on the row.</b> The accept page sends a text code, so add the mobile to the Pipeline row, then ask me to redraft the proposal email.</p>", {})}}},
}}


# Marks Agreement status Signed when the client has accepted the quote online in Xero. Matched on quote Reference = business name.
f4["Get_accepted_quotes"] = xr("GET", "/Quotes?status=ACCEPTED", None, {"For_each_quote_to_make": ["Succeeded", "Failed", "Skipped"]}, retry=True)
A = "items('For_each_accepted')"
ac_row = f"first(body('Row_for_accepted'))"
ac_acts, ac_last, ac_body = safe_fields("Accept", [("Agreement status", "'Signed'"), ("Next action date", local_date(0)),
    ("Notes", f"concat(coalesce({C(ac_row, 'Notes')},''),{NL},'[Quote accepted ',{today_local},']')")], {})
ac_acts["Accept_save"] = sp_update(f"{ac_row}?['ID']", ac_body, {ac_last: ["Succeeded"]})
f4["For_each_accepted"] = {"type": "Foreach", "foreach": f"@coalesce({xj('Get_accepted_quotes')}?['Quotes'],json('[]'))", "runAfter": {"Get_accepted_quotes": ["Succeeded", "Failed", "Skipped"]},
    "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
    "Row_for_accepted": {"type": "Query", "runAfter": {}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
        "where": (f"@and(equals(toLower(trim(coalesce(item()?['Title'],''))),toLower(trim(coalesce({A}?['Reference'],'')))),"
                  f"equals({C('item()', 'Stage')},'Proposal sent'),not(equals({C('item()', 'Agreement status')},'Signed')))")}},
    "If_matched": {"type": "If", "runAfter": {"Row_for_accepted": ["Succeeded"]}, "expression": {"greater": ["@length(body('Row_for_accepted'))", 0]},
        "actions": {**ac_acts, "Accepted_alert": teams(f"<p><b>Quote accepted: @{{{A}?['Reference']}}</b> (@{{{A}?['QuoteNumber']}}). Agreement status is now Signed. Send the deposit link next. Stage moves to Build when the deposit is paid.</p>", {"Accept_save": ["Succeeded"]})},
        "else": {"actions": {}}}}}


def followup(n, days_min, subj, body):
    """Daytime email to a client who has a quote but has not signed. Marked in Notes so it only sends once."""
    F = f"items('For_each_followup_{n}')"
    qd = lambda it: f"substring(coalesce({C(it, 'Notes')},''),add(indexOf(coalesce({C(it, 'Notes')},''),'[Xero quote created '),20),10)"
    age = lambda it: f"div(sub(ticks(startOfDay(convertFromUtc(utcNow(),'{TZ}'))),ticks({qd(it)})),864000000000)"
    hour = f"int(formatDateTime(convertFromUtc(utcNow(),'{TZ}'),'HH'))"
    prev = {"For_each_accepted": ["Succeeded", "Failed", "Skipped"]} if n == 1 else {"For_each_followup_1": ["Succeeded", "Failed", "Skipped"]}
    due = {"type": "Query", "runAfter": prev, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
        "where": (f"@and({NOTES_OK},equals({C('item()', 'Stage')},'Proposal sent'),not(equals({C('item()', 'Agreement status')},'Signed')),"
                  f"not(empty({C('item()', 'Email')})),{notes_has('item()', '[Xero quote created')},not({notes_has('item()', f'[Follow up {n} sent')}),"
                  f"greaterOrEquals({age('item()')},{days_min}),greaterOrEquals({hour},8),less({hour},17))")}}
    fs_acts, fs_last, fs_body = safe_fields(f"Fu{n}", [("Notes", f"concat(coalesce({C(F, 'Notes')},''),{NL},'[Follow up {n} sent ',{today_local},']')")], {f"Send_follow_up_{n}": ["Succeeded"]})
    fs_acts[f"Fu{n}_save"] = sp_update(f"{F}?['ID']", fs_body, {fs_last: ["Succeeded"]})
    first_n = f"first(split(coalesce({C(F, 'Contact name')},'there'),' '))"
    loop = {"type": "Foreach", "foreach": f"@body('Followup_{n}_due')", "runAfter": {f"Followup_{n}_due": ["Succeeded"]},
            "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
        f"Send_follow_up_{n}": approval(C(F, 'Email'), f"'{subj}'", body.replace("FIRST", f"@{{{first_n}}}").replace("LINK", f"{ACCEPT_URL}?t=@{{{C(F, 'Accept token')}}}"), f"{F}?['Title']", "Proposal", f"int({F}?['ID'])", f"Quote sent and not signed after {days_min} days. Standard follow up {n}.", {}), **fs_acts}}
    return {f"Followup_{n}_due": due, f"For_each_followup_{n}": loop}


f4.update(followup(1, 2, "Your Mediawise proposal", f"Hi FIRST,\n\nJust checking you got the proposal: LINK\n\nHappy to talk through any of it, or reply with questions and I will get back to you the same day.\n\n{SIG_TXT}"))
f4.update(followup(2, 5, "Still keen to help", f"Hi FIRST,\n\nLast nudge from me on the proposal. If the timing is not right, no worries at all. If you want to go ahead, you can accept it here: LINK\n\nI can start as soon as the deposit lands.\n\n{SIG_TXT}"))
package("xero/F4_Mediawise_Proposal_sent.zip", "F4 Mediawise Proposal sent", "NEEDS XERO: creates the Xero quote when Stage is Proposal sent, then day 2 and day 5 follow ups",
        {"Recurrence": {**ONE_AT_A_TIME, "type": "Recurrence", "recurrence": {"frequency": "Minute", "interval": 15, "timeZone": TZ}}}, f4, [SP, TM, XR])   # 30 Dec: no Outlook step, so no Outlook reference (it blocked turning F4 on)

# ---------------- F7 Payment received ----------------
# Reads PAID sales invoices from Xero and matches the pipeline row by contact name = Title.
# The invoice Reference must start with "Deposit" or "Final" (F8 writes "Final - <business>").
# SEE ops/specs/F5_Won.md: deposits are currently taken with Stripe links, not Xero invoices.
V7 = "items('For_each_paid_invoice')"
ROW = "first(body('Row_for_invoice'))"
f7 = column_map_actions({})
f7["Get_paid_invoices"] = xr("GET", "/Invoices?where=Status%3D%3D%22PAID%22%20AND%20Type%3D%3D%22ACCREC%22&order=UpdatedDateUTC%20DESC", None, {"Get_pipeline_items": ["Succeeded"]}, retry=True)
# Deposit paid and Final paid are Choice columns (fill in allowed), not Yes/No, so write and check the text "Yes".
dep_set = f"json(concat('{{\"',{M}?['Deposit paid'],'\":\"Yes\"}}'))"
fin_set = f"json(concat('{{\"',{M}?['Final paid'],'\":\"Yes\"}}'))"
stage_acts, stage_last, stage_body = safe_fields("Build", [("Stage", "'Build'")], {"Tick_deposit_paid": ["Succeeded"]})
stage_acts["Stage_save"] = sp_update(f"{ROW}?['ID']", stage_body, {stage_last: ["Succeeded"]})
already = lambda colname: {"not": {"equals": [f"@toLower(string(coalesce({ROW}?[coalesce({M}?['{colname}'],'__none__')],'')))", "yes"]}}
f7["For_each_paid_invoice"] = {"type": "Foreach", "foreach": f"@coalesce({xj('Get_paid_invoices')}?['Invoices'],json('[]'))", "runAfter": {"Get_paid_invoices": ["Succeeded"]},
    "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
    "Row_for_invoice": {"type": "Query", "runAfter": {}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
        "where": f"@equals(toLower(trim(coalesce(item()?['Title'],''))),toLower(trim(coalesce({V7}?['Contact']?['Name'],''))))"}},
    "If_deposit_invoice": {"type": "If", "runAfter": {"Row_for_invoice": ["Succeeded"]},
        "expression": {"and": [{"greater": ["@length(body('Row_for_invoice'))", 0]}, {"equals": [f"@startsWith(toLower(coalesce({V7}?['Reference'],'')),'deposit')", True]},
                               already("Deposit paid"), {"equals": [f"@empty({M}?['Deposit paid'])", False]}]},
        "actions": {"Tick_deposit_paid": sp_update(f"{ROW}?['ID']", "@" + dep_set, {}), **stage_acts,
                    **jobs_upsert("Deposit_job", ROW, "deposit", "Deposit paid", {"Tick_deposit_paid": ["Succeeded"]}),
                    "Deposit_alert": teams(f"<p><b>Deposit paid: @{{{V7}?['Contact']?['Name']}}.</b> Stage moved to Build. Time to start.</p>", {"Stage_save": ["Succeeded", "Failed"]}),
                    "Deposit_text": text_mitch(f"concat('Paid in Xero: ',{V7}?['Contact']?['Name'],' deposit $',formatNumber(float(coalesce({V7}?['Total'],0)),'#,##0'),' inc GST. Stage now Build.')", {"Stage_save": ["Succeeded", "Failed"]})},
        "else": {"actions": {}}},
    "If_final_invoice": {"type": "If", "runAfter": {"If_deposit_invoice": ["Succeeded", "Failed"]},
        "expression": {"and": [{"greater": ["@length(body('Row_for_invoice'))", 0]}, {"equals": [f"@startsWith(toLower(coalesce({V7}?['Reference'],'')),'final')", True]},
                               already("Final paid"), {"equals": [f"@empty({M}?['Final paid'])", False]}]},
        "actions": {"Tick_final_paid": sp_update(f"{ROW}?['ID']", "@" + fin_set, {}),
                    **jobs_upsert("Final_job", ROW, "final", "Final invoice paid", {"Tick_final_paid": ["Succeeded"]}),
                    "Final_alert": teams(f"<p><b>Final invoice paid: @{{{V7}?['Contact']?['Name']}}.</b></p>", {"Tick_final_paid": ["Succeeded"]}),
                    "Final_text": text_mitch(f"concat('Paid in Xero: ',{V7}?['Contact']?['Name'],' final invoice $',formatNumber(float(coalesce({V7}?['Total'],0)),'#,##0'),' inc GST.')", {"Tick_final_paid": ["Succeeded"]})},
        "else": {"actions": {}}},
}}
package("xero/F7_Mediawise_Payment_received.zip", "F7 Mediawise Payment received", "NEEDS XERO: every 2 hours, ticks Deposit paid or Final paid from paid Xero invoices and updates Mediawise Jobs",
        {"Recurrence": {"type": "Recurrence", "recurrence": {"frequency": "Hour", "interval": 2, "timeZone": TZ}}}, f7, [SP, TM, XR])

# ---------------- F8 Go live ----------------
# Mitch sets Stage to "Live". Polls every 15 minutes. Marker "[Go live processed" in Notes stops repeats.
G8 = "items('For_each_go_live')"
f8 = column_map_actions({})
f8["Set_up_contact_id"] = ID_VAR
f8["Go_lives_to_process"] = {"type": "Query", "runAfter": {"Set_up_contact_id": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
    "where": f"@and({NOTES_OK},equals({C('item()', 'Stage')},'Live'),greater(float(coalesce({C('item()', 'Proposal value ex GST')},0)),0),not({notes_has('item()', '[Go live processed')}))"}}
_pv = f"float({C(G8, 'Proposal value ex GST')})"
final_amt = f"float(formatNumber(mul({_pv},if(greater({_pv},{BIG_DEAL_OVER}),{GO_LIVE_PCT_BIG},{GO_LIVE_PCT})),'0.00','en-US'))"
inv_body = {"Invoices": [{"Type": "ACCREC", "Contact": {"ContactID": "@variables('ContactId')"}, "Date": f"@{today_local}",
    "DueDate": f"@formatDateTime(addDays(convertFromUtc(utcNow(),'{TZ}'),7),'yyyy-MM-dd')", "LineAmountTypes": "Exclusive",
    "Reference": f"@concat('Final - ',{G8}?['Title'])", "Status": "DRAFT",
    "LineItems": [{"Description": f"@concat('Final payment, Mediawise Solutions setup for ',{G8}?['Title'])", "Quantity": 1, "UnitAmount": "@" + final_amt, "TaxType": "OUTPUT", **acct}]}]}
inv_id = f"{xj('Create_final_invoice')}?['Invoices']?[0]?['InvoiceID']"
g_acts, g_last, g_body = safe_fields("GoLive", [
    ("Go live date", f"coalesce({C(G8, 'Go live date')},{local_date(0)})"),
    ("Next action date", local_date(30)),
    ("Notes", f"concat(coalesce({C(G8, 'Notes')},''),{NL},'[Go live processed ',{today_local},']')")], {"Draft_how_to_email": ["Succeeded", "Failed"]})
g_acts["GoLive_save"] = sp_update(f"{G8}?['ID']", g_body, {g_last: ["Succeeded"]})
howto = f"Here is your how to guide: {HOWTO_URL}\n\n" if HOWTO_URL else ""
f8["For_each_go_live"] = {"type": "Foreach", "foreach": "@body('Go_lives_to_process')", "runAfter": {"Go_lives_to_process": ["Succeeded"]},
    "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
    **xero_contact_actions("G", f"{G8}?['Title']", C(G8, "Email"), {}),
    "Invoice_body": {"type": "Compose", "runAfter": {"G_if_new_contact": ["Succeeded"]}, "inputs": inv_body},
    "Create_final_invoice": xr("POST", "/Invoices", "@string(outputs('Invoice_body'))", {"Invoice_body": ["Succeeded"]}),
    "Invoice_failed_alert": teams(f"<p><b>No final invoice was confirmed for @{{{G8}?['Title']}}.</b> The contact lookup or the invoice failed. Check Xero for an invoice before the next run, as the flow tries again. Nothing was emailed to the client.</p>", {"Create_final_invoice": ["Failed", "TimedOut", "Skipped"]}),
    # The final invoice stays a DRAFT in Xero. Mitch approves and sends it from Xero himself. Nothing is emailed by Xero.
    "Draft_how_to_email": approval(C(G8, 'Email'), "'You are live'",
        f"Hi @{{first(split(coalesce({C(G8, 'Contact name')},'there'),' '))}},\n\nYour new setup is now live. Your final invoice will follow from Xero in a separate email.\n\n{howto}"
        f"If anything looks off or you want a change, reply to this email or call me on 0409 265 711. I will check in again in 30 days with your results.\n\n{SIG_TXT}",
        f"{G8}?['Title']", "Go live", f"{G8}?['ID']", "Build went live. Standard go live note.", {"Create_final_invoice": ["Succeeded"]}),
    **g_acts,
    **jobs_upsert("Live_job", G8, "golive", "Went live", {"GoLive_save": ["Succeeded"]}),
    "Go_live_alert": teams(f"<p><b>Go live processed: @{{{G8}?['Title']}}.</b> DRAFT final invoice created in Xero (@{{{final_amt}}} ex GST). Check it in Xero, approve and send it. The go live note is waiting in Approvals. 30 day report set.</p>", {"GoLive_save": ["Succeeded"]}),
}}
package("xero/F8_Mediawise_Go_live.zip", "F8 Mediawise Go live", "NEEDS XERO: when Stage is Live, create the final Xero invoice as a DRAFT (Mitch sends it), draft the go live email to Approvals, set the 30 day follow up, update Mediawise Jobs",
        {"Recurrence": {**ONE_AT_A_TIME, "type": "Recurrence", "recurrence": {"frequency": "Minute", "interval": 15, "timeZone": TZ}}}, f8, [SP, TM, OL, XR])


# ---------------- F13 Send approved SMS (4 Dec) ----------------
# Same approval pattern as F11, for rows with Channel SMS. Lives in the solution because it uses the Mobile Message custom connector.
A = "triggerOutputs()?['body']"   # F4 above reuses the name A for its own loop item, so set it back for F13
SMS_TEXT = A_FINAL
sms_msg = {"to": f"@{{{A}?['ToAddress']}}", "message": f"@{{{SMS_TEXT}}}", "custom_ref": f"@{{concat('approval-',string({A}?['ID']))}}"}
if MM_SENDER:
    sms_msg["sender"] = MM_SENDER
send_sms = conn(MM, "SendSms", {"Idempotency-Key": f"@{{concat('approval-',string({A}?['ID']))}}", "body/messages": [sms_msg]}, {})
send_sms["inputs"]["retryPolicy"] = {"type": "none"}
SMS_RES = "body('Send_SMS')?['results']?[0]"
_f13_send = {
        "Send_SMS": send_sms,
        "Check_result": {"type": "If", "runAfter": {"Send_SMS": ["Succeeded"]}, "expression": {"equals": [f"@empty(coalesce({SMS_RES}?['error'],''))", True]},
            "actions": {
                "Mark_sent": team_item(f"{A}?['ID']", "{\"Status\":\"Sent\"}", {}),
                "Log_feedback": feedback_row("if(equals(" + A_STATUS + ",'Approved'),'Approved unchanged','Edited')", {"Mark_sent": ["Succeeded"]}),
            },
            "else": {"actions": {"Provider_rejected_alert": teams(f"<p><b>SMS to @{{{A}?['Client']}} was refused by Mobile Message:</b> @{{coalesce({SMS_RES}?['error'],'no reason given')}}. Check the number and your SMS credit.</p>", {}),
                "Provider_rejected_text": text_mitch(f"concat('SMS to ',coalesce({A}?['Client'],''),' was refused by Mobile Message: ',coalesce({SMS_RES}?['error'],'no reason given'))", {}, urgent=True)}}},
        "Send_failed_alert": teams(f"<p><b>Approved SMS to @{{{A}?['Client']}} did not send.</b> Check the Mobile Message connection and the Approvals list.</p>", {"Send_SMS": ["Failed", "TimedOut"]}),
        "Send_failed_text": text_mitch(f"concat('Approved SMS to ',coalesce({A}?['Client'],''),' did not send. Check F13 in Power Automate.')", {"Send_SMS": ["Failed", "TimedOut"]}, urgent=True),
}
_f13_send["Check_result"]["actions"]["Log_sent_text"] = log_hubspot("''", f"{A}?['ToAddress']", "''", f"{A}?['Client']", "'sms_out'", "''", SMS_TEXT, "''", {"Mark_sent": ["Succeeded"]})
# 29 Dec: F14's first text only goes if the lead still hasn't booked. Checked again here, because Mitch may approve it later.
# 30 Dec: F14 files that text under agent Other (not Outreach), because the Mac outreach agent skips any lead that already has an
# Outreach row in Approvals, so a lead with a mobile never got the outreach email. F13 now finds the first text by its Reasoning.
FIRST_TEXT_REASON = "New enquiry with a mobile number."   # F14 writes it, F13 matches on it
_STAGE13 = "string(coalesce(body('Get_lead_row')?[coalesce(outputs('Column_map')?['Stage'],'__none__')],''))"
_cm13 = column_map_actions({})
_cm13.pop("Get_pipeline_items")
f13 = {"Decision": {"type": "If", "runAfter": {}, "expression": {"and": [
        {"equals": [f"@{A_CHANNEL}", "SMS"]},
        {"or": [{"equals": [f"@{A_STATUS}", "Approved"]}, {"equals": [f"@{A_STATUS}", "Edited"]}]}]},
    "actions": {
        **_cm13,
        "Get_lead_row": sp_get(f"_api/web/lists/getbytitle('{LIST}')/items(@{{int(coalesce({A}?['PipelineID'],0))}})", {"Column_map": ["Succeeded"]}),
        "If_ok_to_send": {"type": "If", "runAfter": {"Get_lead_row": ["Succeeded", "Failed"]},
            "expression": {"or": [{"not": {"startsWith": [f"@coalesce({A}?['Reasoning'],'')", FIRST_TEXT_REASON]}}, {"equals": [f"@contains(createArray('','New lead','Contacted','Nurture'),{_STAGE13})", True]}]},
            "actions": _f13_send,
            "else": {"actions": {
                "Mark_not_sent": team_item(f"{A}?['ID']", "{\"Status\":\"Declined\",\"RejectReason\":\"Not sent: they booked first\"}", {}),
                "Log_not_sent": log_hubspot("''", f"{A}?['ToAddress']", "''", f"{A}?['Client']", "'note'", f"concat('Draft ',string({A}?['ID']),' not sent: they booked first')", SMS_TEXT, "''", {"Mark_not_sent": ["Succeeded", "Failed"]}),
                "Not_sent_text": text_mitch(f"concat('Did not send draft ',string({A}?['ID']),' to ',coalesce({A}?['Client'],''),': they are already at ',{_STAGE13},'.')", {"Mark_not_sent": ["Succeeded", "Failed"]}, urgent=True)}}},
    }, "else": {"actions": {}}}}
# 29 Dec: a new Pending draft (any channel) texts Mitch a short preview. His YES or NO reply comes back through F21.
# "New" means Created equals Modified, so later edits never text again. F14's first text drafts are skipped here because F14 texts its own, fuller alert.
_body13 = f"coalesce({A}?['Draft'],'')"
_snip13 = f"replace(replace(substring({_body13},0,min(length({_body13}),70)),decodeUriComponent('%0D'),' '),decodeUriComponent('%0A'),' ')"
_what13 = f"if(equals({A_CHANNEL},'Email'),coalesce({A}?['Subject'],''),{_snip13})"
f13["If_new_draft"] = {"type": "If", "runAfter": {}, "expression": {"and": [
        {"equals": [f"@{A_STATUS}", "Pending"]},
        {"equals": [f"@string({A}?['Created'])", f"@string({A}?['Modified'])"]},
        {"not": {"contains": [f"@coalesce({A}?['Reasoning'],'')", "New enquiry with a mobile number"]}},
        {"not": {"equals": [f"@coalesce({A}?['Subject'],'')", "Thanks, next step: your deposit"]}}]},
    "actions": {"Text_preview": text_mitch(f"concat('Draft ',string({A}?['ID']),' for ',coalesce({A}?['Client'],''),' (',{A_CHANNEL},'): ',{_what13},'. Reply YES to send or NO to bin.')", {},
                                           ref=f"concat('approve-',string({A}?['ID']))")},
    "else": {"actions": {}}}
package("xero/F13_Mediawise_Send_approved_SMS.zip", "F13 Mediawise Send approved SMS", "NEEDS MOBILE MESSAGE: sends SMS drafts Mitch has approved in Mediawise Approvals (a first text only if the lead still has not booked), marks them Sent, logs feedback and logs the text to HubSpot",
        {"When_an_approval_is_created_or_modified": {"type": "OpenApiConnection", "recurrence": {"frequency": "Minute", "interval": 1}, "splitOn": "@triggerOutputs()?['body/value']",
            "runtimeConfiguration": {"concurrency": {"runs": 1}},
            "inputs": {"host": {"connectionName": SP, "operationId": "GetOnUpdatedItems", "apiId": f"/providers/Microsoft.PowerApps/apis/{SP}"}, "parameters": {"dataset": JOBS_SITE, "table": APPROVALS_ID}, "authentication": "@parameters('$authentication')"}}},
        f13, [SP, TM, MM])


# ---------------- F14 Lead first text (4 Dec) ----------------
# Package import of flows is disabled by the admin, so F1W (HTTP trigger, URL held in Cloudflare) is left alone.
# This flow watches the Pipeline list instead: a new Contacted row with a mobile gets a first text drafted into Approvals.
T14 = "triggerOutputs()?['body']"
f14 = column_map_actions({})
f14.pop("Get_pipeline_items")
inner14 = sms_draft("Lead_sms", col(T14, "Mobile"),
    f"@{{concat('Hi ',first(split(coalesce({col(T14, 'Contact name')},'there'),' ')),', thanks for getting in touch. It is Mitch from Mediawise Solutions. Grab a 20 minute chat here: {BOOK} {SMS_STOP}')}}",
    col(T14, "Title"), "Other", f"int(coalesce({T14}?['ID'],0))",
    FIRST_TEXT_REASON + " Standard first text with the booking link.", [])
# Offer interest is a Choice column: the trigger hands it over as an object, so read its Value (same as Stage above).
_t14 = f"concat('New enquiry: ',coalesce({col(T14, 'Title')},''),', ',coalesce({col(T14, 'Contact name')},''),' ',coalesce({col(T14, 'Mobile')},''),'. Fix first: ',coalesce({col(T14, 'Offer interest')}?['Value'],{col(T14, 'Biggest time drain')},'not given'),'.')"
_draft_id14 = "string(coalesce(body('Lead_sms_draft')?['Id'],body('Lead_sms_draft')?['d']?['Id'],''))"
_who14 = f"concat(coalesce({col(T14, 'Contact name')},''),' (',coalesce({col(T14, 'Title')},''),')')"
inner14["Lead_sms_if_mobile"]["actions"]["Text_Mitch_new_lead"] = text_mitch(f"concat({_who14},' has not booked yet. First text ',{_draft_id14},' is ready. Reply YES to send it.')",
    {"Lead_sms_draft": ["Succeeded"]}, ref=f"concat('approve-',{_draft_id14})")
inner14["Lead_sms_if_mobile"]["actions"]["Text_Mitch_draft_failed"] = text_mitch(f"concat({_who14},' has not booked yet, but the first text could not be drafted, so check Approvals.')", {"Lead_sms_draft": ["Failed", "TimedOut"]})
inner14["Lead_sms_if_mobile"]["else"]["actions"]["Text_Mitch_no_mobile"] = text_mitch(f"concat({_who14},' has not booked yet. No Australian mobile, so no first text.')", {})
# 29 Dec: the site asks people to book straight after the form, so the first text waits. Mitch hears about the enquiry at once;
# after 2 hours, only if they still haven't booked, the first text is drafted for his YES. If they booked, nothing is drafted.
_STAGE14 = "string(coalesce(body('Recheck_row')?[coalesce(outputs('Column_map')?['Stage'],'__none__')],''))"
f14["If_new_enquiry"] = {"type": "If", "runAfter": {"Column_map": ["Succeeded"]}, "expression": {"and": [
        {"equals": [f"@coalesce({col(T14, 'Stage')}?['Value'],{col(T14, 'Stage')})", "Contacted"]}, {"equals": [f"@empty({col(T14, 'Mobile')})", False]}]},
    "actions": {
        "Text_Mitch_enquiry": text_mitch(f"concat({_t14},' If they have not booked in 2 hours, I will draft the first text.')", {}),
        "Wait_2_hours": {"type": "Wait", "runAfter": {"Text_Mitch_enquiry": ["Succeeded", "Failed"]}, "inputs": {"interval": {"count": 2, "unit": "Hour"}}},
        "Recheck_row": sp_get(f"_api/web/lists/getbytitle('{LIST}')/items(@{{{T14}?['ID']}})", {"Wait_2_hours": ["Succeeded"]}),
        "If_not_booked": {"type": "If", "runAfter": {"Recheck_row": ["Succeeded"]},
            "expression": {"equals": [f"@contains(createArray('New lead','Contacted'),{_STAGE14})", True]},
            "actions": inner14, "else": {"actions": {}}},
    }, "else": {"actions": {}}}
# No run limit: each run waits 2 hours, and one at a time would hold back the next enquiry's alert.
package("xero/F14_Mediawise_Lead_first_text.zip", "F14 Mediawise Lead first text", "NEEDS MOBILE MESSAGE: when a Contacted pipeline row with a mobile appears, text Mitch; after 2 hours, if they still have not booked, draft the first text into Approvals",
        {"When_a_pipeline_item_is_created": {"type": "OpenApiConnection", "recurrence": {"frequency": "Minute", "interval": 3}, "splitOn": "@triggerOutputs()?['body/value']",
            "inputs": {"host": {"connectionName": SP, "operationId": "GetOnNewItems", "apiId": f"/providers/Microsoft.PowerApps/apis/{SP}"}, "parameters": {"dataset": SITE, "table": LIST_GUID}, "authentication": "@parameters('$authentication')"}}},
        f14, [SP])


# ---------------- F15 Agreement gateway (5 Dec) ----------------
# HTTP trigger called only by the Cloudflare Pages Function functions/api/agreement.ts (its URL is a secret kept in Cloudflare).
# Actions: get (proposal details for a token), sendcode (instant 2FA text, the ONLY client message that skips Approvals),
# fail (counts a wrong code, locks the link after 5), accept (marks the row Signed and the Xero quote ACCEPTED, drafts the deposit email to Approvals).
# The function makes and checks the 6 digit codes. This flow never sees the secret, it only texts the code it is given.
MAX_TRIES = 5
MAX_SENDS = 5
OFFER_PAY = [  # (words to look for in Offer interest, deposit ex GST, Stripe deposit link)
    ("never miss", 975, "https://book.stripe.com/aFa28teHl5GegxJ5OBf7i02"), ("quotes out", 1475, "https://book.stripe.com/dRm5kFgPt4Ca6X91ylf7i03"),
    ("get paid", 725, "https://book.stripe.com/5kQaEZ0QvfgOa9lfpbf7i04"), ("onboarding", 1475, "https://book.stripe.com/cNifZj1Uz5Gecht4Kxf7i05"),
    ("monday", 1225, "https://book.stripe.com/aFa5kF8iX0lU95h4Kxf7i06"), ("starter", 1475, "https://book.stripe.com/4gMdRbeHl9Wu1CPccZf7i07"),
    ("growth", 2180, "https://book.stripe.com/4gM5kFar5c4C1CPfpbf7i08"), ("full system", 3900, "https://book.stripe.com/bJe3cx42Hb0y81d3Gtf7i09"),
]
def _pick(offer_expr, idx, default):
    e = default
    for rec in reversed(OFFER_PAY):
        e = f"if(contains(toLower({offer_expr}),'{rec[0]}'),{json.dumps(rec[idx]) if idx == 1 else repr(rec[idx])},{e})"
    return e

T15 = lambda k, d="''": f"coalesce(triggerBody()?['{k}'],{d})"
R15 = "first(body('Find_row'))"
OFFER15 = f"coalesce({C(R15, 'Offer interest')},'')"
TRIES = f"int(coalesce({C(R15, 'Accept attempts')},'0'))"
SENDS = f"int(coalesce({C(R15, 'Accept sends')},'0'))"
_d = f"replace(replace(replace(replace(string(coalesce({C(R15, 'Mobile')},'')),' ',''),'-',''),'(',''),')','')"
E164 = f"if(startsWith({_d},'+'),{_d},if(startsWith({_d},'0'),concat('+61',substring({_d},1)),if(startsWith({_d},'61'),concat('+',{_d}),'')))"
MOB = "outputs('Mobile_e164')"
MASK = f"concat('0',substring({MOB},3,1),'** *** ',substring({MOB},sub(length({MOB}),3),3))"
TERMS_MORE = "Prices are in AUD and GST is added. The deposit secures your start date and the balance is due on go live."

def _upd(prefix, pairs, after, extra=None):
    acts, last, body = safe_fields(prefix, pairs, after)
    acts[prefix + "_save"] = sp_update(f"{R15}?['ID']", body, {last: ["Succeeded"]})
    return acts, prefix + "_save"

# get
get_actions = {"Return_details": resp(200, {
    "ok": True, "business": f"@{R15}?['Title']", "contact": f"@coalesce({C(R15, 'Contact name')},'')", "offer": "@" + OFFER15,
    "price": f"@float(coalesce({C(R15, 'Proposal value ex GST')},0))", "carePlan": f"@float(coalesce({C(R15, 'Care plan per month ex GST')},0))",
    "deposit": "@" + _pick(OFFER15, 1, "0"), "agreementStatus": f"@coalesce({C(R15, 'Agreement status')},'')",
    "stage": f"@coalesce({C(R15, 'Stage')},'')", "masked": "@" + MASK, "hasMobile": f"@startsWith({MOB},'+614')",
    "locked": f"@greaterOrEquals({TRIES},{MAX_TRIES})", "terms": QUOTE_TERMS, "more": TERMS_MORE}, {})}

# sendcode (instant, fixed template, nothing else can go out this way)
send_msg = {"to": f"@{{{MOB}}}", "message": f"@{{concat('Your Mediawise code is ',{T15('code')},'. It expires in 10 minutes. If you did not ask for it, ignore this text.')}}",
            "custom_ref": f"@{{concat('code-',string({R15}?['ID']))}}"}
if MM_SENDER:
    send_msg["sender"] = MM_SENDER
send_code = conn(MM, "SendSms", {"Idempotency-Key": f"@{{concat('code-',string({R15}?['ID']),'-',string(utcNow()))}}", "body/messages": [send_msg]}, {})
send_code["inputs"]["retryPolicy"] = {"type": "none"}
sc_upd, sc_last = _upd("Sends", [("Accept sends", f"string(add({SENDS},1))")], {"Send_code": ["Succeeded"]})
sendcode_actions = {
    "Check_code_valid": {"type": "If", "runAfter": {}, "expression": {"and": [
        {"equals": [f"@startsWith({MOB},'+614')", True]}, {"equals": [f"@equals(length({T15('code')}),6)", True]},
        {"less": [f"@{TRIES}", MAX_TRIES]}, {"less": [f"@{SENDS}", MAX_SENDS]},
        {"equals": [f"@coalesce({C(R15, 'Agreement status')},'')", "Sent"]}]},
        "actions": {
            "Send_code": send_code,
            **sc_upd,
            "Return_sent": resp(200, {"ok": True, "masked": "@" + MASK}, {sc_last: ["Succeeded", "Failed"]}),
            "Return_send_failed": resp(502, {"ok": False, "error": "sms_failed"}, {"Send_code": ["Failed", "TimedOut"]}),
        },
        "else": {"actions": {"Return_blocked": resp(429, {"ok": False, "error": "blocked"}, {})}}}}

# fail (a wrong code)
fl_upd, fl_last = _upd("Tries", [("Accept attempts", f"string(add({TRIES},1))")], {})
fail_actions = {**fl_upd,
    "Lock_alert": {"type": "If", "runAfter": {fl_last: ["Succeeded"]}, "expression": {"equals": [f"@add({TRIES},1)", MAX_TRIES]},
        "actions": {"Locked_teams": teams(f"<p><b>Accept link locked for @{{{R15}?['Title']}}.</b> 5 wrong codes. If that was the client, ask them to ring you, then set Accept attempts back to 0 on their pipeline row.</p>", {})}, "else": {"actions": {}}},
    "Return_fail": resp(200, {"ok": True, "attempts": f"@add({TRIES},1)", "locked": f"@greaterOrEquals(add({TRIES},1),{MAX_TRIES})"}, {"Lock_alert": ["Succeeded", "Failed"]})}

# accept
Q_ID = f"split(split(coalesce({C(R15, 'Notes')},''),'[Xero quote id ')[1],']')[0]"
AUDIT = (f"concat('[Agreement accepted ',utcNow(),' by ',{T15('name')},' | verified mobile ending ',substring({MOB},sub(length({MOB}),3),3),' | ip ',{T15('ip')},' | device ',substring({T15('ua')},0,if(greater(length({T15('ua')}),120),120,length({T15('ua')}))),']')")
ac_upd, ac_last = _upd("Acc", [("Agreement status", "'Signed'"), ("Stage", "'Won'"), ("Next action date", local_date(0)), ("Accept attempts", "'0'"),
    ("Notes", f"concat(coalesce({C(R15, 'Notes')},''),{NL},{AUDIT})")], {})
FIRST15 = f"first(split(trim(coalesce({C(R15, 'Contact name')},'there')),' '))"
dep_amt = _pick(OFFER15, 1, "0")
dep_url = _pick(OFFER15, 2, "''")

def quote_status_body(status):
    """Body that re-posts the quote found by Filter_array with a new Status (Xero needs contact, date and lines repeated)."""
    fa = "first(body('Filter_array'))"
    return (f"@json(concat('{{\"Quotes\":[{{\"QuoteID\":\"',{fa}?['QuoteID'],'\",\"Contact\":{{\"ContactID\":\"',{fa}?['Contact']?['ContactID'],"
            f"'\"}},\"Date\":\"',substring({fa}?['DateString'],0,10),'\",\"LineAmountTypes\":\"Exclusive\",\"LineItems\":',string({fa}?['LineItems']),"
            f"',\"Status\":\"{status}\"}}]}}'))")

accept_actions = {
    "Check_accept_valid": {"type": "If", "runAfter": {}, "expression": {"and": [
        {"equals": [f"@coalesce({C(R15, 'Agreement status')},'')", "Sent"]},
        {"greaterOrEquals": [f"@length(trim({T15('name')}))", 3]}, {"equals": [f"@{T15('agreed', 'false')}", True]}]},
        "actions": {
            **ac_upd,
            # Xero only accepts a quote update that repeats its contact, date and lines, so read the quote first.
            # The quote is still a DRAFT here (the client is seeing it for the first time on the accept page) and Xero will not
            # go straight from Draft to Accepted, so set it Sent, then Accepted. No Status filter on the lookup: it would miss drafts.
            "Get_sent_quotes": conn(XR, "GetQuotes", {"xero-tenant-id": XERO_TENANT_ID}, {ac_last: ["Succeeded"]}),
            "Filter_array": {"type": "Query", "runAfter": {"Get_sent_quotes": ["Succeeded"]}, "inputs": {"from": f"@coalesce({xj('Get_sent_quotes')}?['Quotes'],json('[]'))",
                "where": f"@equals(toLower(coalesce(item()?['QuoteID'],'')),toLower({Q_ID}))"}},
            "Mark_quote_sent": xr("POST", "/Quotes", quote_status_body("SENT"), {"Filter_array": ["Succeeded"]}),
            "Mark_quote_accepted": xr("POST", "/Quotes", quote_status_body("ACCEPTED"), {"Mark_quote_sent": ["Succeeded"]}),
            "Draft_deposit_email": {"type": "If", "runAfter": {ac_last: ["Succeeded"]}, "expression": {"equals": [f"@empty({dep_url})", False]},
                "actions": {"Deposit_email": approval(C(R15, 'Email'), "'Thanks, next step: your deposit'",
                    f"Hi @{{{FIRST15}}},\n\nThanks for accepting. Next is the deposit of $@{{formatNumber({dep_amt},'#,##0')}} plus GST, which secures your start date:\n\n@{{{dep_url}}}\n\n"
                    f"As soon as it lands I will send a short onboarding form so I can get started.\n\n{SIG_TXT}",
                    f"{R15}?['Title']", "Proposal", f"int({R15}?['ID'])", "Client accepted on the agreement page (SMS verified). Deposit link for the offer.", {})},
                "else": {"actions": {"Bespoke_alert": teams(f"<p><b>@{{{R15}?['Title']}} accepted, but the offer is bespoke or not recognised.</b> Send the deposit details by hand.</p>", {})}}},
            "Accepted_alert": teams(f"<p><b>Agreement accepted: @{{{R15}?['Title']}}</b> by @{{{T15('name')}}} (code checked by text). Signed, Stage Won. The deposit email is waiting in Approvals.</p>", {ac_last: ["Succeeded"]}),
            # 29 Dec: F15's live id is not the solution id, so these two steps are added in the designer, not by import.
            # They text Mitch straight through the Mobile Message connector F15 already uses (no child flow).
            "Accepted_text": text_mitch_direct(f"concat('Signed: ',{R15}?['Title'],' accepted on the agreement page (',{T15('name')},'). Stage Won. Deposit email draft is next.')", {ac_last: ["Succeeded"]}),
            "Accept_failed_text": text_mitch_direct(f"concat('Accept FAILED to save for ',{R15}?['Title'],'. The client saw an error. Check F15 now.')", {ac_last: ["Failed", "TimedOut"]}),
            "Quote_failed_alert": teams(f"<p>Agreement accepted for @{{{R15}?['Title']}} but Xero would not mark the quote Accepted. Mark it by hand in Xero.</p>", {"Mark_quote_accepted": ["Failed", "TimedOut"]}),
            "Return_accepted": resp(200, {"ok": True}, {ac_last: ["Succeeded"]}),
            "Return_accept_failed": resp(500, {"ok": False, "error": "save_failed"}, {ac_last: ["Failed", "TimedOut"]}),
        },
        "else": {"actions": {"Return_not_allowed": resp(409, {"ok": False, "error": "not_allowed"}, {})}}}}

f15 = column_map_actions({})
f15["Find_row"] = {"type": "Query", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
    "where": f"@and(greater(length({T15('token')}),20),equals({C('item()', 'Accept token')},{T15('token')}))"}}
f15["Route"] = {"type": "If", "runAfter": {"Find_row": ["Succeeded"]}, "expression": {"greater": ["@length(body('Find_row'))", 0]},
    "actions": {
        "Mobile_e164": {"type": "Compose", "runAfter": {}, "inputs": "@" + E164},
        "By_action": {"type": "Switch", "runAfter": {"Mobile_e164": ["Succeeded"]}, "expression": f"@{T15('action')}",
            "cases": {"get": {"case": "get", "actions": get_actions}, "sendcode": {"case": "sendcode", "actions": sendcode_actions},
                      "fail": {"case": "fail", "actions": fail_actions}, "accept": {"case": "accept", "actions": accept_actions}},
            "default": {"actions": {"Return_unknown": resp(400, {"ok": False, "error": "bad_action"}, {})}}}},
    "else": {"actions": {"Return_not_found": resp(404, {"ok": False, "error": "not_found"}, {})}}}
f15["Return_lookup_failed"] = resp(500, {"ok": False, "error": "lookup_failed"}, {"Find_row": ["Failed", "TimedOut", "Skipped"]})
package("xero/F15_Mediawise_Agreement_gateway.zip", "F15 Mediawise Agreement gateway", "HTTP trigger for the website agreement page: sends the instant 2FA text, counts wrong codes, records acceptance (Signed, Won, Xero quote Accepted) and drafts the deposit email to Approvals",
        {"manual": {"type": "Request", "kind": "Http", "inputs": {"method": "POST", "triggerAuthenticationType": "All"}}}, f15, [SP, TM, MM, XR])


# ---------------- F16 Stripe deposits (7 Dec) ----------------
# Deposits are paid on Stripe links, so F7 (Xero) never saw them. This polls completed Stripe Checkout sessions every 15 minutes
# through the read only connector "Stripe Payments", matches the pipeline row by the email the client typed at checkout, and does
# what F7 does for a deposit: Deposit paid Yes, Stage Build, Mediawise Jobs row, Teams alert. Notes get "[Stripe cs_...]" so a payment is never counted twice.
# Only one time payments (mode payment) are handled. Care plan subscriptions are ignored. A payment that matches no row raises one Teams alert.
S16 = "items('For_each_session')"
R16 = "first(body('Row_for_session'))"
f16 = column_map_actions({})
f16["Get_sessions"] = conn(ST, "ListCheckoutSessions", {"status": "complete", "limit": 50}, {"Get_pipeline_items": ["Succeeded"]})
f16["Get_sessions"]["inputs"]["retryPolicy"] = {"type": "none"}
_now_s = "div(sub(ticks(utcNow()),ticks('1970-01-01T00:00:00Z')),10000000)"
f16["Paid_sessions"] = {"type": "Query", "runAfter": {"Get_sessions": ["Succeeded"]}, "inputs": {"from": f"@coalesce({xj('Get_sessions')}?['data'],json('[]'))",
    "where": f"@and(equals(coalesce(item()?['payment_status'],''),'paid'),equals(coalesce(item()?['mode'],''),'payment'),greater(int(coalesce(item()?['created'],0)),sub({_now_s},259200)))"}}
_pay_stage, _pay_last, _pay_body = safe_fields("StripePay", [("Stage", "'Onboarding'"),
    ("Notes", f"concat(coalesce({C(R16, 'Notes')},''),{NL},'[Stripe ',{S16}?['id'],' ',{today_local},']')")], {"Tick_deposit_paid": ["Succeeded"]})
_pay_stage["StripePay_save"] = sp_update(f"{R16}?['ID']", _pay_body, {_pay_last: ["Succeeded"]})
f16["For_each_session"] = {"type": "Foreach", "foreach": "@body('Paid_sessions')", "runAfter": {"Paid_sessions": ["Succeeded"]},
    "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
    # 29 Dec: the accept screen's Pay your deposit button tags the payment with the row's Accept token (client_reference_id),
    # so a deposit paid with another email still matches. The email match stays as the fallback.
    "Rows_by_tag": {"type": "Query", "runAfter": {}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
        "where": f"@and(greater(length(trim(coalesce({S16}?['client_reference_id'],''))),20),equals(coalesce({C('item()', 'Accept token')},''),trim(coalesce({S16}?['client_reference_id'],''))),not(contains(coalesce({C('item()', 'Notes')},''),concat('[Stripe ',{S16}?['id'],' '))))"}},
    "Rows_by_email": {"type": "Query", "runAfter": {"Rows_by_tag": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
        "where": f"@and(greater(length(trim(coalesce({S16}?['customer_details']?['email'],''))),3),equals(toLower(trim(coalesce({C('item()', 'Email')},''))),toLower(trim({S16}?['customer_details']?['email']))),not(contains(coalesce({C('item()', 'Notes')},''),concat('[Stripe ',{S16}?['id'],' '))))"}},
    "Row_for_session": {"type": "Query", "runAfter": {"Rows_by_email": ["Succeeded"]}, "inputs": {"from": "@if(greater(length(body('Rows_by_tag')),0),body('Rows_by_tag'),body('Rows_by_email'))", "where": "@true"}},
    "If_matched": {"type": "If", "runAfter": {"Row_for_session": ["Succeeded"]}, "expression": {"greater": ["@length(body('Row_for_session'))", 0]},
        "actions": {"Tick_deposit_paid": sp_update(f"{R16}?['ID']", "@" + dep_set.replace("ROW", R16).replace(M, M), {}), **_pay_stage,
                    **jobs_upsert("Stripe_job", R16, "deposit", "Deposit paid (Stripe)", {"Tick_deposit_paid": ["Succeeded"]}),
                    "Deposit_alert": teams(f"<p><b>Deposit paid on Stripe: @{{{R16}?['Title']}}.</b> $@{{div(float(coalesce({S16}?['amount_subtotal'],0)),100)}} ex GST. Stage moved to Onboarding. The onboarding form email is ready to approve.</p>", {"StripePay_save": ["Succeeded", "Failed"]}),
                    "Deposit_text": text_mitch(f"concat('Paid on Stripe: ',{R16}?['Title'],' deposit $',formatNumber(div(float(coalesce({S16}?['amount_subtotal'],0)),100),'#,##0'),' + GST. Stage now Onboarding.')", {"StripePay_save": ["Succeeded", "Failed"]})},
        "else": {"actions": {
            "Unmatched_alert": {"type": "If", "runAfter": {}, "expression": {"and": [
                {"greater": [f"@int(coalesce({S16}?['created'],0))", f"@sub({_now_s},1500)"]},
                {"equals": ["@length(body('Row_for_session'))", 0]}]},
                "actions": {"Unmatched_teams": teams(f"<p><b>Stripe payment with no matching pipeline row.</b> @{{{S16}?['customer_details']?['email']}}, $@{{div(float(coalesce({S16}?['amount_subtotal'],0)),100)}} ex GST. Tick Deposit paid by hand, or fix the email on the row.</p>", {}),
                    "Unmatched_text": text_mitch(f"concat('Stripe payment with no pipeline row: ',coalesce({S16}?['customer_details']?['email'],''),' $',formatNumber(div(float(coalesce({S16}?['amount_subtotal'],0)),100),'#,##0'),'. Tick Deposit paid by hand.')", {})},
                "else": {"actions": {}}}}}},
}}
# Once the deposit is recorded, draft the onboarding email into Approvals (first deposit only: R16 holds the row as it was before the tick).
_first16 = f"first(split(trim(coalesce({C(R16, 'Contact name')},'there')),' '))"
f16["For_each_session"]["actions"]["If_matched"]["actions"]["If_first_deposit"] = {"type": "If", "runAfter": {"StripePay_save": ["Succeeded"]},
    "expression": {"not": {"equals": [f"@coalesce({C(R16, 'Deposit paid')},'')", "Yes"]}},
    "actions": {"Draft_onboarding_email": approval(C(R16, 'Email'), "'Next step: your onboarding form'",
        f"Hi @{{{_first16}}},\n\nThanks, your deposit has come through.\n\nThe next step is a short onboarding form so I can get started: https://mediawisesolutions.au/onboarding/\n\nThe form also asks when you would like to kick off.\n\n{SIG_TXT}",
        f"{R16}?['Title']", "Onboarding", f"{R16}?['ID']", "Stripe deposit received. Check it was a deposit, then approve to send the onboarding form.", {})},
    "else": {"actions": {}}}
package("xero/F16_Mediawise_Stripe_deposits.zip", "F16 Mediawise Stripe deposits", "NEEDS STRIPE: every 15 minutes, finds paid Stripe deposits (by the proposal tag, then email), ticks Deposit paid, moves Stage to Onboarding, updates Mediawise Jobs",
        {"Recurrence": {**ONE_AT_A_TIME, "type": "Recurrence", "recurrence": {"frequency": "Minute", "interval": 15, "timeZone": TZ}}}, f16, [SP, TM, ST])

# ---------------- F17 Call notes prompt (7 Dec) ----------------
# After a discovery call has happened, asks Mitch once (Teams) to add the call notes to the pipeline row's Notes. The proposal agent reads Notes,
# so this is how what was said on the call reaches the proposal. "[Call notes asked" in Notes stops repeats. Skips TEST rows.
G17 = "items('For_each_call')"
f17 = column_map_actions({})
f17["Calls_to_ask"] = {"type": "Query", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
    "where": f"@and(equals({C('item()', 'Stage')},'Discovery booked'),not(empty({C('item()', 'Discovery date')})),less(ticks({C('item()', 'Discovery date')}),ticks(addMinutes(utcNow(),-45))),not(startsWith(toUpper(coalesce(item()?['Title'],'')),'TEST')),not({notes_has('item()', '[Call notes asked')}))"}}
_c_acts, _c_last, _c_body = safe_fields("CallAsk", [("Notes", f"concat(coalesce({C(G17, 'Notes')},''),{NL},'[Call notes asked ',{today_local},']')")], {"Call_alert": ["Succeeded"]})
_c_acts["CallAsk_save"] = sp_update(f"{G17}?['ID']", _c_body, {_c_last: ["Succeeded"]})
f17["For_each_call"] = {"type": "Foreach", "foreach": "@body('Calls_to_ask')", "runAfter": {"Calls_to_ask": ["Succeeded"]}, "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
    "Call_alert": teams(f"<p><b>Discovery call done: @{{{G17}?['Title']}}.</b> Add your call notes to the Notes box on their pipeline row (what they want, budget, timing, objections). The proposal agent reads Notes when it drafts the proposal.</p>", {}),
    **_c_acts}}
package("xero/F17_Mediawise_Call_notes_prompt.zip", "F17 Mediawise Call notes prompt", "Every 30 minutes: after a discovery call, one Teams reminder to add call notes to the pipeline row",
        {"Recurrence": {"type": "Recurrence", "recurrence": {"frequency": "Minute", "interval": 30, "timeZone": TZ}}}, f17, [SP, TM])
