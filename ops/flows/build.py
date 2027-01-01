"""Generates the Power Automate legacy import zips for the Mediawise flows.

    python3 build.py            builds F1, F2, F3, F6, F9, F10 (what is live today)
    python3 build.py --xero     also builds F4, F7, F8 (needs the Magnetism Xero connector)
    python3 build.py --out DIR  writes the zips to DIR (default: ops/flows/dist)

No secrets belong in this file. The F6 webhook URL is read from the flow's own trigger
in Power Automate after import, never from here.
"""
import json, uuid, zipfile, datetime, os, sys, argparse

# ===================== CONFIG: the only values you should need to edit =====================
# Google review link used in the F9 results email. Leave EMPTY until Mitch supplies the real
# link (Google Business Profile, "Get more reviews", copy the link). While empty, F9 simply
# leaves the review paragraph out. Do not invent a URL.
REVIEW = "https://g.page/r/CcGJKzY-rve-EBM/review"

# SMS. Off by default. When an SMS connector exists, set SMS_PROVIDER to "twilio" or
# "clicksend", rebuild, and import with Update. While None, the zips contain no SMS step and
# need no SMS connection, so import cannot fail on a missing connector.
SMS_PROVIDER = None
SMS_FROM = ""   # Twilio only: your Twilio number in E.164 (for example +61...). ClickSend does not need it.

# Xero (only used by --xero). Tenant ID is shown in the Magnetism connector once connected.
XERO_TENANT_ID = "df0ff73d-d175-4c60-bc49-4097e1191771"   # Mediawise Solutions (not a secret)
XERO_ACCOUNT_CODE = "200"   # Sales (GST on income). Xero sales account code for quote and invoice lines. Blank leaves Xero's default.
GO_LIVE_PCT = 0.5           # F8 go live invoice = proposal value x GO_LIVE_PCT for setups up to BIG_DEAL_OVER.
GO_LIVE_PCT_BIG = 0.3       # ...and for setups over BIG_DEAL_OVER (bundles: 40% deposit, 30% at build complete, 30% at go live).
BIG_DEAL_OVER = 5000        # The build complete invoice for big deals is raised by hand.
HOWTO_URL = ""              # F8: link to the client how to guide. Blank leaves the link out.

# Every flow email is sent from this shared mailbox, with replies going to ME. The person who owns the Outlook
# connection needs "Send as" on it. Leave EMPTY to send from that person's own mailbox instead.
SENDER = "notifications@mediawisesolutions.au"   # shared mailbox (restored 3 Dec after the user was deleted by mistake). Mitch has Send As; Reply To is Mitch.
# ===========================================================================================

HERE = os.path.dirname(os.path.abspath(__file__))
_ap = argparse.ArgumentParser()
_ap.add_argument("--xero", action="store_true")
_ap.add_argument("--out", default=os.path.join(HERE, "dist"))
ARGS, _ = _ap.parse_known_args()
OUT = ARGS.out
os.makedirs(OUT, exist_ok=True)

SITE = "https://mediawisesolutions667-my.sharepoint.com/personal/mitch_mediawisesolutions_au"
LIST = "Mediawise Pipeline"
ME = "mitch@mediawisesolutions.au"
BOOK = "https://bookings.cloud.microsoft/book/MediawiseSolutions1@mediawisesolutions.au/"
PREP_URL = "https://mediawisesolutions.au/prepare/"   # pre-call questionnaire page; answers come back through F18
SP, TM, OL = "shared_sharepointonline", "shared_teams", "shared_office365"
XR, TW, CS = "shared_xero-20mediawise-5f853cc39e3f7bc368-5f2ca0ac79a8f62c9c", "shared_twilio", "shared_clicksendsms"
# Mobile Message custom connector (ops/sms/mobilemessage.swagger.json). The id is only known once the connector exists:
# read it from the connection details page URL, then pass it as MM_ID=... when building, or paste it here.
HS = os.environ.get("HS_ID", "shared_hubspot-20mediawise-5f853cc39e3f7bc368-5f2ca0ac79a8f62c9c")   # custom connector "HubSpot Mediawise" (ops/hubspot/hubspot.swagger.json), same as F23
ST = "shared_stripe-20payments-5f853cc39e3f7bc368-5f2ca0ac79a8f62c9c"   # custom connector "Stripe Payments" (read only, ops/stripe/stripe.swagger.json)
MM = os.environ.get("MM_ID", "shared_mobile-20message-20sms-5f853cc39e3f7bc368-5f2ca0ac79a8f62c9c")
MM_SENDER = "61420166136"   # Mobile Message sender number (required by their API)
NAMES = {SP: "SharePoint", TM: "Microsoft Teams", OL: "Office 365 Outlook", XR: "Xero Mediawise", TW: "Twilio", CS: "ClickSend SMS", MM: "Mobile Message SMS", ST: "Stripe Payments", HS: "HubSpot Mediawise"}
SMS_API = {"twilio": TW, "clicksend": CS}.get(SMS_PROVIDER)
assert SMS_PROVIDER in (None, "twilio", "clicksend"), "SMS_PROVIDER must be None, 'twilio' or 'clicksend'"
if SMS_PROVIDER == "twilio":
    assert SMS_FROM.startswith("+"), "Twilio needs SMS_FROM in E.164 format"
if REVIEW:
    assert REVIEW.startswith("https://"), "REVIEW must be a full https link"
SMS_APIS = [SMS_API] if SMS_API else []
TZ = "E. Australia Standard Time"
def local_date(days=0):
    """Expression for a yyyy-MM-dd date counted from today in Brisbane. utcNow() alone is a day behind before 10am."""
    return f"formatDateTime(addDays(convertFromUtc(utcNow(),'{TZ}'),{days}),'yyyy-MM-dd')"
M = "outputs('Column_map')"

def col(item, title):
    return f"{item}?[coalesce({M}?['{title}'],'__none__')]"

def conn(api, op, params, after):
    return {"type": "OpenApiConnection", "runAfter": after, "inputs": {"host": {"connectionName": api, "operationId": op, "apiId": f"/providers/Microsoft.PowerApps/apis/{api}"}, "parameters": params, "authentication": "@parameters('$authentication')"}}

def sp_get(uri, after, site=SITE):
    return conn(SP, "HttpRequest", {"dataset": site, "parameters/method": "GET", "parameters/uri": uri, "parameters/headers": {"Accept": "application/json;odata=nometadata"}}, after)

def sp_update(id_expr, body_expr, after, list_name=LIST, site=SITE):
    return conn(SP, "HttpRequest", {"dataset": site, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{list_name}')/items(@{{{id_expr}}})", "parameters/headers": {"Accept": "application/json;odata=nometadata", "Content-Type": "application/json;odata=nometadata", "IF-MATCH": "*", "X-HTTP-Method": "MERGE"}, "parameters/body": body_expr}, after)

def email(to, subject, body, after):
    params = {"emailMessage/To": to, "emailMessage/Subject": subject, "emailMessage/Body": body, "emailMessage/Importance": "Normal"}
    if not SENDER:
        return conn(OL, "SendEmailV2", params, after)
    # Operation and parameter names read from the designer's code view on 29 Nov.
    return conn(OL, "SharedMailboxSendEmailV2", {"emailMessage/MailboxAddress": SENDER, **params, "emailMessage/ReplyTo": ME}, after)

# ---- Approvals helper (3 Dec): flows never email a client directly. They write a Pending draft; Mitch approves; F11 sends. ----
JOBS_SITE_AP = "https://mediawisesolutions667.sharepoint.com/sites/MediawiseSolutions"
APPROVALS_LIST = "Mediawise Approvals"
SIG_TXT = "Cheers,\nMitch Harris\nMediawise Solutions\n0409 265 711"
def approval(to, subject, draft, client, agent, pipeline_id, reasoning, after, channel="Email"):
    """Create ONE Pending row in Mediawise Approvals. Channel Email; draft is plain text (F11 turns line breaks into <br>).
    pipeline_id must be an expression that returns a number (SharePoint rejects it as text or float())."""
    body = {"Title": "@concat(" + client + ",': '," + subject + ")",
            "PipelineID": "@" + pipeline_id, "Client": "@" + client, "Agent": agent, "Channel": channel, "ToAddress": "@" + to,
            "Subject": "@" + subject, "Draft": draft, "Reasoning": reasoning, "Status": "Pending"}
    return conn(SP, "HttpRequest", {"dataset": JOBS_SITE_AP, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{APPROVALS_LIST}')/items",
                "parameters/headers": {"Accept": "application/json;odata=nometadata", "Content-Type": "application/json;odata=nometadata"}, "parameters/body": body}, after)

def teams(body, after):
    return conn(TM, "PostMessageToConversation", {"poster": "Flow bot", "location": "Chat with Flow bot", "body/recipient": ME, "body/messageBody": body}, after)

# ---- Text Mitch (29 Dec): every text to Mitch goes through the child flow F20 (sms_alerts.py). ----
# F20 answers straight away, so the calling flow never waits. It holds non urgent texts between 9 pm and 7 am Brisbane,
# then sends through the Mobile Message SMS connector. Ref is the Mobile Message custom_ref: "approve-<Approvals ID>" means
# a reply of YES or NO to that text approves or rejects that draft (F21). Anything else uses "alert".
MITCH_MOBILE = "61409265711"   # Mitch's own mobile (0409 265 711, already in the email signature)
F20_NAME = "F20 Mediawise Text Mitch"
F20_ID = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'mediawise.flow.' + F20_NAME)).lower()   # same rule as solution.py, so the call finds it
def text_mitch(message, after, ref="'alert'", urgent=False):
    """Run the F20 child flow. message and ref are expressions without the leading @. Only works inside the solution."""
    return {"type": "Workflow", "runAfter": after, "inputs": {"host": {"workflowReferenceName": F20_ID},
            "body": {"text": "@{" + message + "}", "text_1": "@{" + ref + "}", "boolean": urgent}}}

# ---- Log to HubSpot (29 Dec): every write to HubSpot goes through the child flow F24 (hubspot_flows.py). ----
# HubSpot holds each prospect's full history; Power Automate still does the work. F24 answers straight away, so callers never wait.
F24_NAME = "F24 Mediawise Log to HubSpot"
F24_ID = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'mediawise.flow.' + F24_NAME)).lower()
def log_hubspot(email_x, mobile_x, name_x, business_x, kind_x, subject_x, body_x, stage_x, after):
    """Run F24. Every argument is an expression without the leading @. kind: note, email, sms_out, sms_in or stage. Only works inside the solution."""
    keys = ["text", "text_1", "text_2", "text_3", "text_4", "text_5", "text_6", "text_7"]
    vals = [email_x, mobile_x, name_x, business_x, kind_x, subject_x, body_x, stage_x]
    return {"type": "Workflow", "runAfter": after, "inputs": {"host": {"workflowReferenceName": F24_ID},
            "body": {k: "@{coalesce(" + v + ",'')}" for k, v in zip(keys, vals)}}}

def sms_actions(prefix, mobile_expr, text, after):
    """Optional SMS step. Returns {} (nothing added, no SMS connection needed) while SMS_PROVIDER is None.
    When on: turns an Australian mobile into +61 format, sends only to +614 numbers, and never stops the flow if it fails.
    Operation ids come from the Microsoft connector reference: Twilio SendMessage (from, to, body),
    ClickSend sms_send (to, body)."""
    if not SMS_API:
        return {}
    d = f"replace(replace(replace(replace(string(coalesce({mobile_expr},'')),' ',''),'-',''),'(',''),')','')"
    e164 = f"if(startsWith({d},'+'),{d},if(startsWith({d},'0'),concat('+61',substring({d},1)),if(startsWith({d},'61'),concat('+',{d}),'')))"
    num = f"outputs('{prefix}_number')"
    if SMS_PROVIDER == "twilio":
        send = conn(TW, "SendMessage", {"from": SMS_FROM, "to": f"@{{{num}}}", "body": text}, {})
    else:
        send = conn(CS, "sms_send", {"to": f"@{{{num}}}", "body": text}, {})
    return {
        prefix + "_number": {"type": "Compose", "runAfter": {k: ["Succeeded", "Failed", "Skipped"] for k in after}, "inputs": "@" + e164},
        prefix + "_send_if_mobile": {"type": "If", "runAfter": {prefix + "_number": ["Succeeded"]},
            "expression": {"equals": [f"@startsWith({num},'+614')", True]}, "actions": {prefix + "_send": send}, "else": {"actions": {}}},
    }

SMS_STOP = "Reply STOP to opt out."

def sms_draft(prefix, mobile_expr, text, client, agent, pipeline_id, reasoning, after):
    """SMS goes through Approvals like email: a Pending row with Channel SMS and the mobile in ToAddress (F13 sends it once Approved).
    Only writes a row when the number is an Australian mobile. mobile_expr and client are expressions without the leading @."""
    d = f"replace(replace(replace(replace(string(coalesce({mobile_expr},'')),' ',''),'-',''),'(',''),')','')"
    e164 = f"if(startsWith({d},'+'),{d},if(startsWith({d},'0'),concat('+61',substring({d},1)),if(startsWith({d},'61'),concat('+',{d}),'')))"
    num = f"outputs('{prefix}_number')"
    return {
        prefix + "_number": {"type": "Compose", "runAfter": {k: ["Succeeded", "Failed", "Skipped"] for k in after}, "inputs": "@" + e164},
        prefix + "_if_mobile": {"type": "If", "runAfter": {prefix + "_number": ["Succeeded"]},
            "expression": {"equals": [f"@startsWith({num},'+614')", True]},
            "actions": {prefix + "_draft": approval(num, "'SMS'", text, client, agent, pipeline_id, reasoning, {}, "SMS")}, "else": {"actions": {}}},
    }

def column_map_actions(after):
    """Reads the list's columns so flows can use display names, whatever the internal names are."""
    return {
        "Get_list_columns": sp_get(f"_api/web/lists/getbytitle('{LIST}')/fields?$filter=Hidden eq false and ReadOnlyField eq false&$select=Title,InternalName,TypeAsString", after),
        "Select_title_to_internal_name": {"type": "Select", "runAfter": {"Get_list_columns": ["Succeeded"]}, "inputs": {"from": "@body('Get_list_columns')?['value']", "select": "@concat('\"',item()?['Title'],'\":\"',item()?['InternalName'],'\"')"}},
        "Column_map": {"type": "Compose", "runAfter": {"Select_title_to_internal_name": ["Succeeded"]}, "inputs": "@json(concat('{',join(body('Select_title_to_internal_name'),','),'}'))"},
        "Get_pipeline_items": sp_get(f"_api/web/lists/getbytitle('{LIST}')/items?$top=5000", {"Column_map": ["Succeeded"]}),
    }

TEXT_TYPES = ("Text", "Note", "Choice", "DateTime", "Boolean")

def safe_fields(prefix, pairs, after, columns="Get_list_columns", types=TEXT_TYPES):
    """Returns (actions, body_expr). Writes only to columns that exist on the list, matched by display name.
    Only Text, Note, Choice, DateTime and Boolean columns are written. Number, Currency, Integer, URL,
    Lookup, MultiChoice and anything else are skipped, because a plain string would make SharePoint reject the
    whole update (and with it the lead or the status change).
    Only pass Number or Currency in types when every value for those columns is already a number or null.
    columns is the action that read the target list's columns (the Pipeline by default)."""
    vals = "json('{}')"
    for title, val in pairs:
        vals = f"setProperty({vals},'{title}',{val})"
    v, f, sel = f"{prefix}_values", f"{prefix}_columns_found", f"{prefix}_pairs"
    enc = f"string(createArray(outputs('{v}')?[item()?['Title']]))"
    allowed = ",".join(f"'{t}'" for t in types)
    acts = {
        v: {"type": "Compose", "runAfter": after, "inputs": "@" + vals},
        f: {"type": "Query", "runAfter": {v: ["Succeeded"]}, "inputs": {"from": f"@body('{columns}')?['value']", "where": f"@and(contains(outputs('{v}'),item()?['Title']),contains(createArray({allowed}),item()?['TypeAsString']))"}},
        sel: {"type": "Select", "runAfter": {f: ["Succeeded"]}, "inputs": {"from": f"@body('{f}')", "select": f"@concat('\"',item()?['InternalName'],'\":',substring({enc},1,sub(length({enc}),2)))"}},
    }
    return acts, sel, f"@json(concat('{{',join(body('{sel}'),','),'}}'))"

def sp_update_safe(prefix, id_expr, pairs, after):
    acts, last, body = safe_fields(prefix, pairs, after)
    acts[prefix + "_save"] = sp_update(id_expr, body, {last: ["Succeeded"]})
    return acts

PKGS = []

def package(fname, disp, desc, trigger, actions, apis_used):
    apis_used = list(dict.fromkeys(apis_used))
    definition = {"$schema": "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#", "contentVersion": "1.0.0.0",
                  "parameters": {"$connections": {"defaultValue": {}, "type": "Object"}, "$authentication": {"defaultValue": {}, "type": "SecureObject"}},
                  "triggers": trigger, "actions": actions, "outputs": {}}
    PKGS.append((fname, disp, definition, apis_used))
    flow = str(uuid.uuid4()); apis = {}; conns = {}; res = {}
    for api in apis_used:
        a = str(uuid.uuid4()); c = str(uuid.uuid4()); apis[api] = a; conns[api] = c
        res[a] = {"id": f"/providers/Microsoft.PowerApps/apis/{api}", "name": api, "type": "Microsoft.PowerApps/apis", "suggestedCreationType": "Existing", "details": {"displayName": NAMES[api], "iconUri": ""}, "configurableBy": "System", "hierarchy": "Child", "dependsOn": []}
        res[c] = {"type": "Microsoft.PowerApps/apis/connections", "suggestedCreationType": "Existing", "creationType": "Existing", "details": {"displayName": NAMES[api], "iconUri": ""}, "configurableBy": "User", "hierarchy": "Child", "dependsOn": [a]}
    res = {flow: {"type": "Microsoft.Flow/flows", "suggestedCreationType": "New", "creationType": "Existing, New, Update", "details": {"displayName": disp}, "configurableBy": "User", "hierarchy": "Root", "dependsOn": list(apis.values()) + list(conns.values())}, **res}
    manifest = {"schema": "1.0", "details": {"displayName": disp, "description": desc, "createdTime": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "packageTelemetryId": str(uuid.uuid4()), "creator": "Mediawise Solutions", "sourceEnvironment": ""}, "resources": res}
    fdef = {"name": flow, "id": f"/providers/Microsoft.Flow/flows/{flow}", "type": "Microsoft.Flow/flows", "properties": {"apiId": "/providers/Microsoft.PowerApps/apis/shared_logicflows", "displayName": disp, "definition": definition, "connectionReferences": {api: {"connectionName": f"shared-{api.split('_')[1]}-{uuid.uuid4()}", "source": "Invoker", "id": f"/providers/Microsoft.PowerApps/apis/{api}", "tier": "NotSpecified"} for api in apis_used}, "flowFailureAlertSubscribed": False}}
    zpath = os.path.join(OUT, fname)
    os.makedirs(os.path.dirname(zpath), exist_ok=True)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, indent=1))
        z.writestr("Microsoft.Flow/flows/manifest.json", json.dumps({"packageSchemaVersion": "1.0", "flowAssets": {"assetPaths": [flow]}}))
        z.writestr(f"Microsoft.Flow/flows/{flow}/definition.json", json.dumps(fdef, indent=1))
        z.writestr(f"Microsoft.Flow/flows/{flow}/apisMap.json", json.dumps(apis))
        z.writestr(f"Microsoft.Flow/flows/{flow}/connectionsMap.json", json.dumps(conns))
    # sanity: every expression's parentheses balance
    txt = json.dumps(definition)
    assert txt.count("(") == txt.count(")"), fname
    assert "createArray()" not in txt, fname + ": createArray() with no arguments, use json('[]')"
    print("built", fname)

SIG = "<p>Cheers,<br>Mitch Harris<br>Mediawise Solutions<br>0409 265 711</p>"


# ---------------- F1 New lead ----------------
J = "outputs('Parse_Jotform_submission')"
def g(key):
    n = key.split("_")[0]
    return f"coalesce({J}?['{key}'],{J}?['{n}_{key}'])"
biz = f"{g('q2_textbox0')}"
TD = "replace(replace(replace(replace(replace(string(coalesce(" + g('q7_checkbox5') + """,'')),'","','; '),'["',''),'"]',''),'[]',''),'{}','')"""
f1_pairs = [
    ("Title", biz), ("Business name", biz),
    ("Contact name", f"concat({g('q3_fullname1')}?['first'],' ',{g('q3_fullname1')}?['last'])"),
    ("Email", f"{g('q5_email3')}"),
    ("Mobile", f"{g('q4_phone2')}?['full']"),
    ("Industry", f"{g('q6_dropdown4')}"),
    ("Source", f"if(or(empty({g('q9_textbox7')}),equals({g('q9_textbox7')},'?')),'Website',{g('q9_textbox7')})"),
    ("Campaign", f"coalesce({g('q10_textbox8')},'')"),
    ("Biggest time drain", TD),
    ("Stage", "'Contacted'"),
    ("Next action date", local_date(1)),
    ("Notes", f"concat('Ad: ',coalesce({g('q11_textbox9')},''),'. Note: ',coalesce({g('q8_textarea6')},''))"),
]
expected = [t for t, _ in f1_pairs if t not in ("Title", "Business name")]
f1_actions = {
    "Raw_request": {"type": "Compose", "runAfter": {}, "inputs": "@coalesce(triggerFormDataValue('rawRequest'),'{}')"},
    "Parse_Jotform_submission": {"type": "Compose", "runAfter": {"Raw_request": ["Succeeded"]},
        "inputs": "@if(startsWith(trim(string(outputs('Raw_request'))),'\"'),json(json(string(outputs('Raw_request')))),json(string(outputs('Raw_request'))))"},
}
cm = column_map_actions({"Parse_Jotform_submission": ["Succeeded"]})
cm.pop("Get_pipeline_items")
f1_actions.update(cm)
fa, last, body = safe_fields("Lead", f1_pairs, {"Column_map": ["Succeeded"]})
f1_actions.update(fa)
f1_actions["Create_pipeline_item"] = conn(SP, "HttpRequest", {"dataset": SITE, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{LIST}')/items", "parameters/headers": {"Accept": "application/json;odata=nometadata", "Content-Type": "application/json;odata=nometadata"}, "parameters/body": body}, {last: ["Succeeded"]})
f1_actions["Columns_not_found"] = {"type": "Query", "runAfter": {"Create_pipeline_item": ["Succeeded", "Failed", "Skipped"]}, "inputs": {"from": "@createArray(" + ",".join(f"'{t}'" for t in expected) + ")", "where": f"@empty({M}?[item()])"}}
f1_actions["Alert_Mitch_in_Teams"] = teams(
    f"<p><b>New lead: @{{{biz}}}</b></p><p>@{{{g('q3_fullname1')}?['first']}} @{{{g('q3_fullname1')}?['last']}} | @{{{g('q4_phone2')}?['full']}} | @{{{g('q5_email3')}}}</p>"
    f"<p>Industry: @{{{g('q6_dropdown4')}}}<br>Time drain: @{{{TD}}}<br>Note: @{{{g('q8_textarea6')}}}<br>Ad: @{{{g('q11_textbox9')}}}</p>"
    "<p>@{if(equals(actions('Create_pipeline_item')?['status'],'Succeeded'),'Added to the pipeline as Contacted.','<b>The pipeline row was NOT created. Add this lead by hand.</b>')}</p>"
    "@{if(empty(body('Columns_not_found')),'',concat('<p><b>Fix your list:</b> these columns were not found, so they were skipped: ',join(body('Columns_not_found'),', '),'</p>'))}",
    {"Columns_not_found": ["Succeeded", "Failed", "Skipped"]})
# Optional SMS to the lead with the booking link. Off until SMS_PROVIDER is set.
f1_actions.update(sms_actions("Lead_sms", f"{g('q4_phone2')}?['full']",
    f"@{{concat('Hi ',coalesce({g('q3_fullname1')}?['first'],'there'),', thanks for getting in touch. It is Mitch from Mediawise Solutions. Grab a 20 minute chat here: {BOOK} {SMS_STOP}')}}",
    ["Create_pipeline_item"]))
f1_actions["If_answers_came_through_blank"] = {"type": "If", "runAfter": {"Alert_Mitch_in_Teams": ["Succeeded", "Failed"]},
    "expression": {"equals": [f"@empty({biz})", True]},
    "actions": {"Email_Mitch_the_raw_data": email(ME, "F1 check: raw enquiry data",
        "<p>F1 couldn't read the form answers. This is what Jotform sent, for Claude to look at.</p><p><b>rawRequest:</b></p><pre>@{outputs('Raw_request')}</pre><p><b>Full request:</b></p><pre>@{string(triggerBody())}</pre><p><b>Form fields:</b></p><pre>@{string(triggerOutputs()?['body']?['$multipart'])}</pre>", {})},
    "else": {"actions": {}}}
package("F1_Mediawise_New_lead.zip", "F1 Mediawise New lead", "Jotform enquiry to Mediawise Pipeline list and Teams alert",
        {"manual": {"type": "Request", "kind": "Http", "inputs": {"method": "POST"}}}, f1_actions, [SP, TM, OL] + SMS_APIS)

# ---------------- F1W Website enquiry (replaces the Jotform F1 once the on-site form is live) ----------------
# The site form posts to a Cloudflare function, which checks it and forwards { answers, tracking } here.
# Same pipeline row and Teams alert as F1, plus the diagnostic answers and the hidden tracking details.
LIST_GUID = "1cfc97f6-52fd-4c4d-8f87-e5f9a4961d05"   # Mediawise Pipeline list id (not a secret)
def wa(k):   # answer
    return f"coalesce(triggerBody()?['answers']?['{k}'],'')"
def wt(k):   # tracking detail
    return f"coalesce(triggerBody()?['tracking']?['{k}'],'')"
def one_line(x):   # safe to place inside a JSON string in the Teams card
    return "replace(replace(replace(replace(string(" + x + "),'\\','/'),'\"',''''),decodeUriComponent('%0A'),' '),decodeUriComponent('%0D'),' ')"
SOURCES = f"join(coalesce(triggerBody()?['answers']?['sources'],json('[]')),'; ')"
FOLLOW = [("calls_missed", "Calls unanswered a week"), ("reply_speed", "Web or email reply speed"), ("accounting_which", "Accounting software"),
          ("f1_afterhours", "Auto reply after hours"), ("f1_logged", "Enquiries logged in one place"),
          ("f2_template", "Quotes from a template"), ("f2_visit", "Quotes need a visit first"),
          ("f3_overdue", "Invoices unpaid past 30 days"), ("f3_reminders", "Overdue reminders automatic"),
          ("f4_email", "Client details by email"), ("f4_agreement", "Client signs before work"),
          ("f5_one_place", "Numbers tracked in one place"), ("f5_others", "Others need the numbers"), ("unsure_hurts", "Costs the most")]
NOTE = "concat(" + ",".join(f"if(empty({wa(k)}),'',concat('{lbl}: ',{wa(k)},decodeUriComponent('%0A')))" for k, lbl in FOLLOW) + \
       f",if(empty({wt('ref')}),'',concat('Referral code: ',{wt('ref')},decodeUriComponent('%0A'))),if(empty({wt('utm_content')}),'',concat('Ad: ',{wt('utm_content')},decodeUriComponent('%0A'))),'Landing page: ',{wt('landing_page')},decodeUriComponent('%0A'),'Came from: ',{wt('referrer')})"
fw_pairs = [
    ("Title", wa("business")), ("Business name", wa("business")), ("Contact name", wa("name")), ("Email", wa("email")), ("Mobile", wa("mobile")),
    ("Industry", wa("industry")),
    ("Source", f"if(not(empty({wt('utm_source')})),{wt('utm_source')},if(not(empty({wt('ref')})),'referral','website'))"),
    ("Campaign", wt("utm_campaign")),
    ("Biggest time drain", f"if(empty({wa('unsure_hurts')}),{wa('first_fix')},{wa('unsure_hurts')})"),
    ("Offer interest", wa("first_fix")),
    ("Stage", "'Contacted'"), ("Next action date", local_date(1)),
    ("Team size", wa("team")), ("Enquiry sources", SOURCES), ("Quote time", wa("quote_time")), ("Invoice chasing", wa("invoice_chasing")),
    ("Accounting software", wa("accounting")), ("Missed enquiries", wa("miss_enquiries")), ("Retype details", wa("retype_details")),
    ("Onboarding varies", wa("onboarding_varies")), ("Know numbers", wa("know_numbers")), ("Call OK", wa("call_ok")),
    ("GA client ID", wt("ga_client_id")), ("Notes", NOTE),
]
fw_expected = [t for t, _ in fw_pairs if t not in ("Title", "Business name")]
fw = column_map_actions({})
fw.pop("Get_pipeline_items")
fa, last, body = safe_fields("Lead", fw_pairs, {"Column_map": ["Succeeded"]})
fw.update(fa)
fw["Create_pipeline_item"] = conn(SP, "HttpRequest", {"dataset": SITE, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{LIST}')/items", "parameters/headers": {"Accept": "application/json;odata=nometadata", "Content-Type": "application/json;odata=nometadata"}, "parameters/body": body}, {last: ["Succeeded"]})
fw["Columns_not_found"] = {"type": "Query", "runAfter": {"Create_pipeline_item": ["Succeeded", "Failed", "Skipped"]}, "inputs": {"from": "@createArray(" + ",".join(f"'{t}'" for t in fw_expected) + ")", "where": f"@empty({M}?[item()])"}}
ITEM_ID = "coalesce(body('Create_pipeline_item')?['Id'],body('Create_pipeline_item')?['d']?['Id'],'')"
SRC_TXT = "concat(" + wt("utm_source") + ",' '," + wt("utm_campaign") + ")"
CARD = {"type": "AdaptiveCard", "version": "1.4",
    "body": [
        {"type": "TextBlock", "size": "Large", "weight": "Bolder", "text": f"New enquiry: @{{{one_line(wa('business'))}}}"},
        {"type": "FactSet", "facts": [
            {"title": "Contact", "value": f"@{{{one_line(wa('name'))}}}"},
            {"title": "Mobile", "value": f"@{{{one_line(wa('mobile'))}}}"},
            {"title": "Email", "value": f"@{{{one_line(wa('email'))}}}"},
            {"title": "Fix first", "value": f"@{{{one_line(wa('first_fix'))}}}"},
            {"title": "Call this week", "value": f"@{{{one_line(wa('call_ok'))}}}"},
            {"title": "Source", "value": "@{" + one_line(SRC_TXT) + "}"},
        ]},
        {"type": "TextBlock", "wrap": True, "text": "@{if(equals(actions('Create_pipeline_item')?['status'],'Succeeded'),'Added to the pipeline as Contacted.','The pipeline row was NOT created. Add this lead by hand.')}"},
    ],
    "actions": [{"type": "Action.OpenUrl", "title": "Open pipeline item",
                 "url": f"{SITE}/_layouts/15/listform.aspx?PageType=4&ListId={LIST_GUID}&ID=@{{{ITEM_ID}}}"}]}
fw["Alert_Mitch_in_Teams"] = conn(TM, "PostCardToConversation", {"poster": "Flow bot", "location": "Chat with Flow bot", "body/recipient": ME, "body/messageBody": json.dumps(CARD)}, {"Columns_not_found": ["Succeeded", "Failed", "Skipped"]})
fw["Note_missing_columns"] = {"type": "If", "runAfter": {"Alert_Mitch_in_Teams": ["Succeeded", "Failed"]},
    "expression": {"equals": ["@empty(body('Columns_not_found'))", False]},
    "actions": {"Tell_Mitch_in_Teams": teams("<p><b>Fix your list:</b> these Pipeline columns were not found, so they were skipped: @{join(body('Columns_not_found'),', ')}</p>", {})},
    "else": {"actions": {}}}
package("F1W_Mediawise_Website_enquiry.zip", "F1W Mediawise Website enquiry", "On-site enquiry form to Mediawise Pipeline list and Teams card",
        {"manual": {"type": "Request", "kind": "Http", "inputs": {"method": "POST"}}}, fw, [SP, TM] + SMS_APIS)

# ---------------- F2 Lead nudge ----------------
I = "items('For_each_lead')"
first = f"first(split(coalesce({col(I,'Contact name')},'there'),' '))"
# Whole calendar days in Brisbane, so a lead from any time yesterday gets the day 1 email this morning.
day_start = lambda x: f"ticks(startOfDay(convertFromUtc({x},'{TZ}')))"
days = f"div(sub({day_start('utcNow()')},{day_start(I + '?[' + chr(39) + 'Created' + chr(39) + ']')}),864000000000)"
f2_emails = {
    "1": ("Quick follow up from Mitch",
          f"Hi @{{{first}}},\n\nThanks again for reaching out yesterday. If it's easier to talk it through than type it out, grab a 20 minute slot here and we'll look at where the time is going:\n{BOOK}\n\nNo slides, no hard sell.\n\n{SIG_TXT}"),
    "3": ("Still keen to help",
          f"Hi @{{{first}}},\n\nJust checking this didn't get buried. Most owners I talk to have one or two jobs that eat hours every week, and they're usually quicker to fix than people expect.\n\nIf you want a straight answer on whether I can help, pick a time here: {BOOK}\nOr just reply to this email.\n\n{SIG_TXT}"),
    "7": ("Last one from me",
          f"Hi @{{{first}}},\n\nI won't keep filling your inbox. If the timing isn't right, no worries at all.\n\nWhenever you're ready, the booking link is here: {BOOK}\nOr reply and I'll get back to you.\n\n{SIG_TXT}"),
}
cases = {}
for d, (subj, body) in f2_emails.items():
    # Draft only. Mitch approves in Mediawise Approvals; F11 sends. (SMS nudges will also go through Approvals once an SMS connector exists.)
    acts = {"Draft_day_" + d: approval(col(I, "Email"), f"'{subj}'", body, f"{I}?['Title']", "Outreach", f"{I}?['ID']",
                f"Lead has not booked a discovery call {d} day(s) after their enquiry. Standard day {d} follow up.", {})}
    if d == "7":
        acts.update(sp_update_safe("Nurture", f"{I}?['ID']", [("Stage", "'Nurture'"), ("Next action date", local_date(30))], {"Draft_day_7": ["Succeeded"]}))
    cases["Day_" + d] = {"case": int(d), "actions": acts}
f2_actions = column_map_actions({})
f2_actions["Contacted_leads_not_booked"] = {"type": "Query", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']", "where": f"@and(equals(item()?[coalesce({M}?['Stage'],'__none__')],'Contacted'),empty(item()?[coalesce({M}?['Discovery date'],'__none__')]),not(empty(item()?[coalesce({M}?['Email'],'__none__')])))"}}
f2_actions["For_each_lead"] = {"type": "Foreach", "foreach": "@body('Contacted_leads_not_booked')", "runAfter": {"Contacted_leads_not_booked": ["Succeeded"]},
    "actions": {"Days_since_enquiry": {"type": "Switch", "expression": f"@{days}", "cases": cases, "default": {"actions": {}}, "runAfter": {}}}}
package("F2_Mediawise_Lead_nudge.zip", "F2 Mediawise Lead nudge", "Daily follow up emails for leads who haven't booked a discovery call",
        {"Recurrence": {"type": "Recurrence", "recurrence": {"frequency": "Day", "interval": 1, "schedule": {"hours": ["8"], "minutes": [0]}, "timeZone": TZ}}},
        f2_actions, [SP, OL] + SMS_APIS)

# ---------------- F3 Discovery booked ----------------
T = "triggerOutputs()?['body']"
# last(): rows come back oldest first, so a lead who enquired twice books against the newest row.
L3 = "last(body('Find_matching_lead'))"
CALL_DAY = f"formatDateTime(convertFromUtc(concat({T}?['start'],'Z'),'{TZ}'),'dddd d MMMM')"
CALL_TIME = f"formatDateTime(convertFromUtc(concat({T}?['start'],'Z'),'{TZ}'),'h:mm tt')"
def PREP_EMAIL_HTML(opening):
    """HTML email with the questionnaire link. The link carries the pipeline row id and email, which F18 checks."""
    first = f"first(split(coalesce({L3}?[coalesce({M}?['Contact name'],'__none__')],'there'),' '))"
    link = f"concat('{PREP_URL}?id=',string({L3}?['ID']),'&e=',encodeUriComponent(coalesce({L3}?[coalesce({M}?['Email'],'__none__')],'')))"
    return (f"<p>Hi @{{{first}}},</p><p>{opening}</p>"
            "<p>Before we talk, there's a short questionnaire to fill in. It takes about 5 minutes and needs to be done before the call, "
            "so we can spend the 20 minutes on what matters to you. If a section doesn't fit your business, just pick Not applicable.</p>"
            f"<p><a href=\"@{{{link}}}\">Fill in the questionnaire</a></p>"
            "<p>See you then.</p><p>Cheers,<br>Mitch Harris<br>Mediawise Solutions<br>0409 265 711</p>")
# 30 Dec: the trigger splits on body/value so triggerOutputs()?['body'] is one event (without it every field was empty and no lead ever matched).
# 29 Dec: a booking matches the enquiry by email OR mobile, so a different email typed at Bookings no longer makes a second row
# (the nudges then stopped too). The mobile match compares the last 9 digits of the row's mobile with the digits in the event body.
_email_in_event = f"and(not(empty(item()?[coalesce({M}?['Email'],'__none__')])),contains(toLower(concat({T}?['requiredAttendees'],';',{T}?['optionalAttendees'],';',{T}?['body'])),toLower(item()?[coalesce({M}?['Email'],'__none__')])))"
_row_mob = f"replace(replace(replace(replace(replace(string(coalesce(item()?[coalesce({M}?['Mobile'],'__none__')],'')),' ',''),'-',''),'(',''),')',''),'+','')"
_ev_digits = f"replace(replace(replace(replace(string(coalesce({T}?['body'],'')),' ',''),'-',''),'(',''),')','')"
# The row's mobile is padded with 9 x's before taking the last 9 characters, because Power Automate evaluates every part of
# and() and a substring with a negative start would fail the whole query on a row with a short or empty mobile.
_row_mob_pad = f"concat('xxxxxxxxx',{_row_mob})"
_mobile_in_event = f"and(greaterOrEquals(length({_row_mob}),9),contains({_ev_digits},substring({_row_mob_pad},sub(length({_row_mob_pad}),9),9)))"
f3_actions = column_map_actions({})
f3_actions["Find_matching_lead"] = {"type": "Query", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
    "where": f"@and(or({_email_in_event},{_mobile_in_event}),contains(createArray('New lead','Contacted','Nurture'),item()?[coalesce({M}?['Stage'],'__none__')]))"}}
lead_first = f"first(split(coalesce({L3}?[coalesce({M}?['Contact name'],'__none__')],'there'),' '))"
f3_actions["If_a_lead_booked"] = {"type": "If", "runAfter": {"Find_matching_lead": ["Succeeded"]},
    "expression": {"greater": ["@length(body('Find_matching_lead'))", 0]},
    "actions": {
        **sp_update_safe("Booked", f"{L3}?['ID']", [("Stage", "'Discovery booked'"), ("Discovery date", f"concat({T}?['start'],'Z')"), ("Next action date", f"formatDateTime(convertFromUtc(concat({T}?['start'],'Z'),'{TZ}'),'yyyy-MM-dd')")], {}),
        # 27 Dec (Mitch): the questionnaire email goes to the prospect AUTOMATICALLY, no Approvals step, because he needs the
        # answers before the call. Skipped if they already did it on the website straight after booking.
        "If_questionnaire_not_done": {"type": "If", "runAfter": {"Booked_save": ["Succeeded", "Failed"]},
            "expression": {"not": {"contains": [f"@coalesce({L3}?[coalesce({M}?['Notes'],'__none__')],'')", "Pre-call questionnaire"]}},
            "actions": {"Questionnaire_html": {"type": "Compose", "runAfter": {}, "inputs": PREP_EMAIL_HTML("Looking forward to our chat on @{" + CALL_DAY + "} at @{" + CALL_TIME + "}.")},
                "Send_questionnaire_email": email(f"@{{{L3}?[coalesce({M}?['Email'],'__none__')]}}", "Before our chat: a few quick questions",
                "@{outputs('Questionnaire_html')}", {"Questionnaire_html": ["Succeeded"]}),
                "Log_questionnaire_email": log_hubspot(f"{L3}?[coalesce({M}?['Email'],'__none__')]", "''", f"{L3}?[coalesce({M}?['Contact name'],'__none__')]", f"{L3}?['Title']",
                    "'email'", "'Before our chat: a few quick questions'", "outputs('Questionnaire_html')", "''", {"Send_questionnaire_email": ["Succeeded"]})},
            "else": {"actions": {}}},
        # Reminder 3 hours before, only when the call was booked more than 6 hours ahead and the answers still aren't in.
        "If_booked_well_ahead": {"type": "If", "runAfter": {"If_questionnaire_not_done": ["Succeeded", "Failed", "Skipped"]},
            "expression": {"greater": [f"@ticks(concat({T}?['start'],'Z'))", "@ticks(addHours(utcNow(),6))"]},
            "actions": {
                "Wait_until_3_hours_before": {"type": "Wait", "runAfter": {}, "inputs": {"until": {"timestamp": f"@{{addHours(concat({T}?['start'],'Z'),-3)}}"}}},
                "Recheck_lead": sp_get(f"_api/web/lists/getbytitle('{LIST}')/items(@{{{L3}?['ID']}})", {"Wait_until_3_hours_before": ["Succeeded"]}),
                "If_still_not_done": {"type": "If", "runAfter": {"Recheck_lead": ["Succeeded"]},
                    "expression": {"not": {"contains": [f"@coalesce(body('Recheck_lead')?[coalesce({M}?['Notes'],'__none__')],'')", "Pre-call questionnaire"]}},
                    "actions": {"Reminder_html": {"type": "Compose", "runAfter": {}, "inputs": PREP_EMAIL_HTML("Just a quick reminder before our chat at @{" + CALL_TIME + "} today.")},
                        "Send_questionnaire_reminder": email(f"@{{{L3}?[coalesce({M}?['Email'],'__none__')]}}", "Quick reminder before our chat today",
                        "@{outputs('Reminder_html')}", {"Reminder_html": ["Succeeded"]}),
                        "Log_questionnaire_reminder": log_hubspot(f"{L3}?[coalesce({M}?['Email'],'__none__')]", "''", f"{L3}?[coalesce({M}?['Contact name'],'__none__')]", f"{L3}?['Title']",
                            "'email'", "'Quick reminder before our chat today'", "outputs('Reminder_html')", "''", {"Send_questionnaire_reminder": ["Succeeded"]})},
                    "else": {"actions": {}}},
            }, "else": {"actions": {}}},
        "Wait_until_30_minutes_before": {"type": "Wait", "runAfter": {"If_booked_well_ahead": ["Succeeded", "Failed", "Skipped"]}, "inputs": {"until": {"timestamp": f"@{{addMinutes(concat({T}?['start'],'Z'),-30)}}"}}},
        "Reread_lead": sp_get(f"_api/web/lists/getbytitle('{LIST}')/items(@{{{L3}?['ID']}})", {"Wait_until_30_minutes_before": ["Succeeded"]}),
        "Remind_Mitch_in_Teams": teams(
            f"<p><b>Discovery call in 30 minutes: @{{{L3}?['Title']}}</b></p><p>@{{{L3}?[coalesce({M}?['Contact name'],'__none__')]}} | @{{{L3}?[coalesce({M}?['Mobile'],'__none__')]}} | @{{{L3}?[coalesce({M}?['Email'],'__none__')]}}</p><p>Industry: @{{{L3}?[coalesce({M}?['Industry'],'__none__')]}}<br>Biggest time drain: @{{{L3}?[coalesce({M}?['Biggest time drain'],'__none__')]}}<br>Source: @{{{L3}?[coalesce({M}?['Source'],'__none__')]}} @{{{L3}?[coalesce({M}?['Campaign'],'__none__')]}}<br>Questionnaire: @{{if(contains(coalesce(body('Reread_lead')?[coalesce({M}?['Notes'],'__none__')],''),'Pre-call questionnaire'),'done, answers below','NOT done')}}<br>Notes: @{{body('Reread_lead')?[coalesce({M}?['Notes'],'__none__')]}}</p>",
            {"Reread_lead": ["Succeeded", "Failed"]}),
        "Text_Mitch_call_soon": text_mitch(f"concat('Call in 30 min: ',{L3}?['Title'],', ',coalesce({L3}?[coalesce({M}?['Contact name'],'__none__')],''),' ',coalesce({L3}?[coalesce({M}?['Mobile'],'__none__')],''),'. Questionnaire ',if(contains(coalesce(body('Reread_lead')?[coalesce({M}?['Notes'],'__none__')],''),'Pre-call questionnaire'),'done.','NOT done.'))", {"Reread_lead": ["Succeeded", "Failed"]}),
    }, "else": {"actions": {
        # Fallback (3 Dec): someone booked the 20 minute chat without sending the enquiry form and has no pipeline row at all.
        # Existing clients already have a row (any stage), so they are left alone. Other calendar events are ignored by the subject check.
        "Guest_emails": {"type": "Query", "runAfter": {}, "inputs": {"from": f"@split(concat(coalesce({T}?['requiredAttendees'],''),';',coalesce({T}?['optionalAttendees'],'')),';')",
            "where": "@and(not(empty(trim(item()))),not(contains(createArray('mitch@mediawisesolutions.au','mitch@mediawisesolutions.com.au','mediawisesolutions1@mediawisesolutions.au'),toLower(trim(item())))))"}},
        "Any_row_for_guest": {"type": "Query", "runAfter": {"Guest_emails": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
            "where": f"@and(not(empty(item()?[coalesce({M}?['Email'],'__none__')])),contains(toLower(concat(coalesce({T}?['requiredAttendees'],''),';',coalesce({T}?['optionalAttendees'],''))),toLower(item()?[coalesce({M}?['Email'],'__none__')])))"}},
        "If_booked_without_form": {"type": "If", "runAfter": {"Any_row_for_guest": ["Succeeded"]},
            "expression": {"and": [{"greater": ["@length(body('Guest_emails'))", 0]}, {"equals": ["@length(body('Any_row_for_guest'))", 0]},
                {"contains": [f"@toLower(coalesce({T}?['subject'],''))", "20 minute chat"]}]},
            "actions": {
                **{k: v for k, v in safe_fields("Walkin", [
                    ("Title", "first(body('Guest_emails'))"), ("Email", "first(body('Guest_emails'))"), ("Source", "'booking_link'"),
                    ("Stage", "'Discovery booked'"), ("Discovery date", f"concat({T}?['start'],'Z')"),
                    ("Next action date", f"formatDateTime(convertFromUtc(concat({T}?['start'],'Z'),'{TZ}'),'yyyy-MM-dd')"),
                    ("Notes", f"concat('Booked the calendar without the enquiry form. Booking details: ',substring(coalesce({T}?['body'],''),0,min(length(coalesce({T}?['body'],'')),1200)))")], {})[0].items()},
                "Walkin_create": conn(SP, "HttpRequest", {"dataset": SITE, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{LIST}')/items", "parameters/headers": {"Accept": "application/json;odata=nometadata", "Content-Type": "application/json;odata=nometadata"}, "parameters/body": "@json(concat('{',join(body('Walkin_pairs'),','),'}'))"}, {"Walkin_pairs": ["Succeeded"]}),
                "Walkin_alert": teams(f"<p><b>Booked without the enquiry form: @{{first(body('Guest_emails'))}}</b></p><p>Call on @{{formatDateTime(convertFromUtc(concat({T}?['start'],'Z'),'{TZ}'),'dddd d MMMM')}} at @{{formatDateTime(convertFromUtc(concat({T}?['start'],'Z'),'{TZ}'),'h:mm tt')}}. A basic pipeline row was added (Discovery booked). Check the booking details and ask them the discovery questions on the call.</p>", {"Walkin_create": ["Succeeded", "Failed"]}),
                "Walkin_text": text_mitch(f"concat('New booking without the form: ',first(body('Guest_emails')),', ',formatDateTime(convertFromUtc(concat({T}?['start'],'Z'),'{TZ}'),'ddd d MMM h:mm tt'),'. Pipeline row added.')", {"Walkin_create": ["Succeeded", "Failed"]}),
            }, "else": {"actions": {}}},
    }}}
package("F3_Mediawise_Discovery_booked.zip", "F3 Mediawise Discovery booked", "When a lead books a call: update the pipeline, email the pre-call questionnaire (automatic), remind them 3 hours before if not done, remind Mitch 30 minutes before",
        {"When_a_new_event_is_created": {"type": "OpenApiConnection", "recurrence": {"frequency": "Minute", "interval": 3}, "splitOn": "@triggerOutputs()?['body/value']",
            "inputs": {"host": {"connectionName": OL, "operationId": "CalendarGetOnNewItemsV3", "apiId": f"/providers/Microsoft.PowerApps/apis/{OL}"}, "parameters": {"table": "Calendar"}, "authentication": "@parameters('$authentication')"}}},
        f3_actions, [SP, OL, TM])

# ---------------- F10 Monday numbers ----------------
V = "body('Get_pipeline_items')?['value']"
week_ago = "addDays(utcNow(),-7)"
f10 = column_map_actions({})
q = lambda name, where, after: {name: {"type": "Query", "runAfter": {after: ["Succeeded"]}, "inputs": {"from": f"@{V}", "where": "@" + where}}}
f10.update(q("New_leads_this_week", f"greaterOrEquals(item()?['Created'],{week_ago})", "Get_pipeline_items"))
f10.update(q("Calls_coming_up", f"and(not(empty(item()?[coalesce({M}?['Discovery date'],'__none__')])),greaterOrEquals(coalesce(item()?[coalesce({M}?['Discovery date'],'__none__')],'1900-01-01'),utcNow()),lessOrEquals(coalesce(item()?[coalesce({M}?['Discovery date'],'__none__')],'9999-12-31'),addDays(utcNow(),7)))", "New_leads_this_week"))
f10.update(q("Proposals_out", f"equals(item()?[coalesce({M}?['Stage'],'__none__')],'Proposal sent')", "Calls_coming_up"))
f10.update(q("Active_projects", f"contains(createArray('Won','Onboarding','Build'),item()?[coalesce({M}?['Stage'],'__none__')])", "Proposals_out"))
f10.update(q("Care_plans", f"equals(item()?[coalesce({M}?['Stage'],'__none__')],'Care plan')", "Active_projects"))
f10.update(q("Overdue_next_actions", f"and(not(empty(item()?[coalesce({M}?['Next action date'],'__none__')])),less(coalesce(item()?[coalesce({M}?['Next action date'],'__none__')],'9999-12-31'),utcNow()),not(contains(createArray('Lost','Live','Care plan'),item()?[coalesce({M}?['Stage'],'__none__')])))", "Care_plans"))
for src, field, colname in [("Proposals_out", "proposals", "Proposal value ex GST"), ("Care_plans", "careplans", "Care plan per month ex GST")]:
    prev = list(f10.keys())[-1]
    f10[f"Sum_{field}_values"] = {"type": "Select", "runAfter": {prev: ["Succeeded"]}, "inputs": {"from": f"@body('{src}')", "select": f"@string(coalesce(item()?[coalesce({M}?['{colname}'],'__none__')],0))"}}
    f10[f"Total_{field}"] = {"type": "Compose", "runAfter": {f"Sum_{field}_values": ["Succeeded"]}, "inputs": f"@xpath(xml(json(concat('{{\"r\":{{\"v\":[',join(body('Sum_{field}_values'),','),if(empty(body('Sum_{field}_values')),'0',',0'),']}}}}'))),'sum(/r/v)')"}
f10["Leads_table"] = {"type": "Select", "runAfter": {"Total_careplans": ["Succeeded"]}, "inputs": {"from": "@body('New_leads_this_week')", "select": {"Business": "@item()?['Title']", "Source": f"@item()?[coalesce({M}?['Source'],'__none__')]", "Campaign": f"@item()?[coalesce({M}?['Campaign'],'__none__')]", "Stage": f"@item()?[coalesce({M}?['Stage'],'__none__')]"}}}
f10["Leads_HTML"] = {"type": "Table", "runAfter": {"Leads_table": ["Succeeded"]}, "inputs": {"from": "@body('Leads_table')", "format": "HTML"}}
f10["Overdue_table"] = {"type": "Select", "runAfter": {"Leads_HTML": ["Succeeded"]}, "inputs": {"from": "@body('Overdue_next_actions')", "select": {"Business": "@item()?['Title']", "Stage": f"@item()?[coalesce({M}?['Stage'],'__none__')]", "Was due": f"@formatDateTime(item()?[coalesce({M}?['Next action date'],'__none__')],'d MMM')"}}}
f10["Overdue_HTML"] = {"type": "Table", "runAfter": {"Overdue_table": ["Succeeded"]}, "inputs": {"from": "@body('Overdue_table')", "format": "HTML"}}
aud = lambda x: f"formatNumber(float({x}),'C0','en-AU')"
f10["Email_Mitch"] = email(ME, "Mediawise Monday numbers: @{formatDateTime(convertFromUtc(utcNow(),'%s'),'d MMM')}" % TZ,
    "<h2 style=\"font-family:Georgia,serif;font-weight:400\">Monday numbers</h2>"
    "<table cellpadding=\"6\" style=\"border-collapse:collapse;font-family:Segoe UI,Arial,sans-serif\">"
    "<tr><td>New leads, last 7 days</td><td><b>@{length(body('New_leads_this_week'))}</b></td></tr>"
    "<tr><td>Discovery calls, next 7 days</td><td><b>@{length(body('Calls_coming_up'))}</b></td></tr>"
    "<tr><td>Proposals out</td><td><b>@{length(body('Proposals_out'))}</b>, worth @{" + aud("outputs('Total_proposals')") + "} ex GST</td></tr>"
    "<tr><td>Active projects (Won to Build)</td><td><b>@{length(body('Active_projects'))}</b></td></tr>"
    "<tr><td>Care plans</td><td><b>@{length(body('Care_plans'))}</b>, @{" + aud("outputs('Total_careplans')") + "} a month ex GST</td></tr>"
    "</table>"
    "<h3 style=\"font-family:Georgia,serif;font-weight:400\">New leads by source</h3>@{body('Leads_HTML')}"
    "<h3 style=\"font-family:Georgia,serif;font-weight:400\">Overdue next actions</h3>@{if(empty(body('Overdue_next_actions')),'<p>Nothing overdue.</p>',body('Overdue_HTML'))}"
    "<p style=\"color:#666\">Cash received will be added once the Xero connector is set up.</p>",
    {"Overdue_HTML": ["Succeeded"]})
package("F10_Mediawise_Monday_numbers.zip", "F10 Mediawise Monday numbers", "Monday 7am email with the pipeline numbers",
        {"Recurrence": {"type": "Recurrence", "recurrence": {"frequency": "Week", "interval": 1, "schedule": {"weekDays": ["Monday"], "hours": ["7"], "minutes": [0]}, "timeZone": TZ}}},
        f10, [SP, OL])

# ---------------- shared bits for F6 and F9 ----------------
LIB = "/personal/mitch_mediawisesolutions_au/Documents"
NL = "decodeUriComponent('%0A')"
TEMPLATE = "/Documents/Templates/Mediawise Results Report Template.docx"
def clean(x):
    e = f"coalesce({x},'Unnamed client')"
    for ch in ["/", "\\", ":", "*", "?", '"', "<", ">", "|", "#", "%"]:
        e = f"replace({e},'{ch}',' ')"
    return f"trim({e})"
def sp_create_file(folder_expr, name_expr, body_expr, after):
    return conn(SP, "CreateFile", {"dataset": SITE, "folderPath": folder_expr, "name": name_expr, "body": body_expr}, after)
def sp_get_file(path_expr, after):
    return conn(SP, "GetFileContentByPath", {"dataset": SITE, "path": path_expr, "inferContentType": True}, after)
def sp_create_item(body_expr, after):
    return conn(SP, "HttpRequest", {"dataset": SITE, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{LIST}')/items", "parameters/headers": {"Accept": "application/json;odata=nometadata", "Content-Type": "application/json;odata=nometadata"}, "parameters/body": body_expr}, after)

# ---------------- F6 Onboarding received ----------------
def G(qid, name):
    """Jotform rawRequest key, whichever way it arrives."""
    return f"coalesce({J}?['q{qid}_{name}'],{J}?['q{qid}_q{qid}_{name}'],{J}?['{name}'])"
def arr(x):
    return f"if(empty({x}),json('[]'),json(if(startsWith(trim(string({x})),'['),string({x}),concat('[\"',string({x}),'\"]'))))"
B6 = G(3, "textbox1")
CN = G(4, "fullname2")
EM = G(5, "email3")
PH = G(6, "phone4")
ALERTS, USED, SYSNAMES, ACCESS, NOACCESS, HOURS, REPLY, NUMS = G(7, "textarea5"), G(9, "checkbox7"), G(10, "textbox8"), G(12, "checkbox10"), G(13, "textarea11"), G(15, "textbox13"), G(16, "dropdown14"), G(17, "textarea15")
KO = G(22, "preferredKickoff")
pad = lambda v: f"substring(concat('0',string({v})),sub(length(concat('0',string({v}))),2),2)"
KO_DATE = f"if(empty({KO}?['year']),'',concat({KO}?['year'],'-',{pad(KO + '?[' + chr(39) + 'month' + chr(39) + ']')},'-',{pad(KO + '?[' + chr(39) + 'day' + chr(39) + ']')}))"
KO_TEXT = f"if(empty({KO}?['year']),'not given',concat({KO}?['day'],'/',{KO}?['month'],'/',{KO}?['year'],' ',coalesce({KO}?['timeInput'],concat({KO}?['hour'],':',{KO}?['min'])),' ',coalesce({KO}?['ampm'],'')))"
FOLDER = f"concat('/Documents/Clients/',outputs('Client_name'))"
FOLDER_URL = f"concat('{SITE}/Documents/Clients/',encodeUriComponent(outputs('Client_name')))"
MATCH = "first(body('Find_client_row'))"
STR = lambda x: f"replace(replace(replace(replace(string(coalesce({x},'')),'\",\"','; '),'[\"',''),'\"]',''),'[]','')"

f6 = {
    "Raw_request": {"type": "Compose", "runAfter": {}, "inputs": "@coalesce(triggerFormDataValue('rawRequest'),'{}')"},
    "Parse_Jotform_submission": {"type": "Compose", "runAfter": {"Raw_request": ["Succeeded"]},
        "inputs": "@if(startsWith(trim(string(outputs('Raw_request'))),'\"'),json(json(string(outputs('Raw_request')))),json(string(outputs('Raw_request'))))"},
}
f6["Client_name"] = {"type": "Compose", "runAfter": {"Parse_Jotform_submission": ["Succeeded"]}, "inputs": "@" + clean(B6)}
f6.update(column_map_actions({"Client_name": ["Succeeded"]}))
f6["Find_client_row"] = {"type": "Query", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
    "where": f"@and(not(equals(item()?[coalesce({M}?['Stage'],'__none__')],'Lost')),or(and(not(empty({EM})),equals(toLower(trim(coalesce(item()?[coalesce({M}?['Email'],'__none__')],''))),toLower(trim(coalesce({EM},''))))),equals(toLower(trim(coalesce(item()?['Title'],''))),toLower(trim(coalesce({B6},''))))))"}}
f6["Missing_access"] = {"type": "Query", "runAfter": {"Find_client_row": ["Succeeded"]}, "inputs": {"from": "@" + arr(USED), "where": f"@not(contains({arr(ACCESS)},item()))"}}
f6["Access_gaps"] = {"type": "Compose", "runAfter": {"Missing_access": ["Succeeded"]}, "inputs": f"@or(greater(length(body('Missing_access')),0),not(empty(trim(coalesce({NOACCESS},'')))))"}
answers_html = (f"<h2>Onboarding: @{{{B6}}}</h2><p>Received @{{formatDateTime(convertFromUtc(utcNow(),'{TZ}'),'d MMM yyyy h:mm tt')}}</p>"
    f"<p><b>Main contact:</b> @{{{CN}?['first']}} @{{{CN}?['last']}}, @{{{EM}}}, @{{{PH}?['full']}}</p>"
    f"<p><b>Alerts go to:</b> @{{{ALERTS}}}</p><p><b>Systems used:</b> @{{{STR(USED)}}}<br><b>System names:</b> @{{{SYSNAMES}}}</p>"
    f"<p><b>Access given on:</b> @{{{STR(ACCESS)}}}<br><b>Couldn't give access to:</b> @{{{NOACCESS}}}</p>"
    f"<p><b>Business hours:</b> @{{{HOURS}}}<br><b>Reply expected:</b> @{{{REPLY}}}</p><p><b>Numbers they know:</b> @{{{NUMS}}}</p>"
    f"<p><b>Preferred kickoff:</b> @{{{KO_TEXT}}}</p>")
f6["Save_answers_to_client_folder"] = sp_create_file("@" + FOLDER, "Onboarding answers.html", answers_html, {"Access_gaps": ["Succeeded"]})
UP = "items('For_each_upload')"
f6["Uploads"] = {"type": "Compose", "runAfter": {"Save_answers_to_client_folder": ["Succeeded", "Failed"]}, "inputs": "@" + arr(f"coalesce({G(20, 'logoCurrent')},{J}?['temp_upload']?['q20_logoCurrent'])")}
f6["Links_not_saved"] = {"type": "InitializeVariable", "runAfter": {"Uploads": ["Succeeded", "Failed"]}, "inputs": {"variables": [{"name": "LinksNotSaved", "type": "string", "value": ""}]}}
f6["For_each_upload"] = {"type": "Foreach", "foreach": "@outputs('Uploads')", "runAfter": {"Links_not_saved": ["Succeeded"]}, "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
    "Download_file": {"type": "Http", "runAfter": {}, "inputs": {"method": "GET", "uri": f"@{UP}"}},
    "If_it_is_a_real_file": {"type": "If", "runAfter": {"Download_file": ["Succeeded", "Failed"]},
        "expression": {"and": [{"equals": ["@outputs('Download_file')?['statusCode']", 200]}, {"not": {"contains": ["@toLower(string(outputs('Download_file')?['headers']?['Content-Type']))", "text/html"]}}]},
        "actions": {"Save_upload": sp_create_file("@" + FOLDER, f"@{{decodeUriComponent(last(split({UP},'/')))}}", "@body('Download_file')", {})},
        "else": {"actions": {"Keep_the_link": {"type": "AppendToStringVariable", "runAfter": {}, "inputs": {"name": "LinksNotSaved", "value": f"<li><a href=\"@{{{UP}}}\">@{{decodeUriComponent(last(split({UP},'/')))}}</a></li>"}}}}},
}}
notes6 = (f"concat(coalesce({MATCH}?[coalesce({M}?['Notes'],'__none__')],''),if(empty({MATCH}),'',concat({NL},{NL})),"
          f"'Onboarding received ',formatDateTime(convertFromUtc(utcNow(),'{TZ}'),'d MMM'),'. Alerts to: ',coalesce({ALERTS},''),'. Hours: ',coalesce({HOURS},''),"
          f"'. Reply expected: ',coalesce({REPLY},''),'. Systems: ',{STR(SYSNAMES)},'. Kickoff wanted: ',{KO_TEXT},'. Folder: ',{FOLDER_URL})")
pairs6 = [("Stage", "'Build'"), ("Kickoff date", f"if(empty({KO_DATE}),null,{KO_DATE})"), ("Baseline", f"coalesce({NUMS},'')"),
          ("Next action date", local_date("if(outputs('Access_gaps'),3,1)")), ("Client folder", FOLDER_URL), ("Notes", notes6)]
new_pairs6 = [("Title", B6), ("Contact name", f"concat({CN}?['first'],' ',{CN}?['last'])"), ("Email", EM), ("Mobile", f"{PH}?['full']")] + pairs6
upd_acts, upd_last, upd_body = safe_fields("Onboard", pairs6, {})
new_acts, new_last, new_body = safe_fields("NewClient", new_pairs6, {})
upd_acts["Update_client_row"] = sp_update(f"{MATCH}?['ID']", upd_body, {upd_last: ["Succeeded"]})
new_acts["Create_client_row"] = sp_create_item(new_body, {new_last: ["Succeeded"]})
f6["If_client_is_in_the_pipeline"] = {"type": "If", "runAfter": {"For_each_upload": ["Succeeded", "Failed", "Skipped"]}, "expression": {"greater": ["@length(body('Find_client_row'))", 0]},
    "actions": upd_acts, "else": {"actions": new_acts}}
first6 = f"coalesce({CN}?['first'],'there')"
f6["If_access_is_missing"] = {"type": "If", "runAfter": {"If_client_is_in_the_pipeline": ["Succeeded", "Failed"]}, "expression": {"and": [{"equals": ["@outputs('Access_gaps')", True]}, {"equals": [f"@empty(trim(coalesce({EM},'')))", False]}]},
    "actions": {"Draft_access_email": approval(EM, "'One thing before we kick off'",
        f"Hi @{{{first6}}},\n\nThanks for filling in the onboarding form. That's most of the setup done.\n\nTo get started I still need access to:\n@{{join(body('Missing_access_list'),decodeUriComponent('%0A'))}}\n"
        f"@{{if(empty(trim(coalesce({NOACCESS},''))),'',concat(decodeUriComponent('%0A'),'You mentioned: ',{NOACCESS},'. Happy to talk that through on a quick call if it helps.',decodeUriComponent('%0A')))}}"
        f"\nInvite {ME} as a user on each one, then reply to this email and I'll take it from there.\n\n{SIG_TXT}",
        f"coalesce({MATCH}?['Title'],'New client')", "Onboarding", f"coalesce({MATCH}?['ID'],0)", "Onboarding form came in with missing access. Standard access request.",
        {"Missing_access_list": ["Succeeded"]}),
        "Missing_access_list": {"type": "Select", "runAfter": {}, "inputs": {"from": "@body('Missing_access')", "select": "@concat('- ',item())"}}},
    "else": {"actions": {}}}
cols_bad = "if(greater(length(body('Find_client_row')),0),body('Onboard_values'),body('NewClient_values'))"
f6["Alert_Mitch_in_Teams"] = teams(
    f"<p><b>Onboarding in: @{{{B6}}}</b></p><p>@{{{CN}?['first']}} @{{{CN}?['last']}} | @{{{PH}?['full']}} | @{{{EM}}}</p>"
    f"<p>Kickoff wanted: @{{{KO_TEXT}}}<br>Systems: @{{{STR(USED)}}} (@{{{SYSNAMES}}})<br>Reply expected: @{{{REPLY}}}</p>"
    f"<p>@{{if(outputs('Access_gaps'),concat('<b>Access still missing:</b> ',join(body('Missing_access'),', '),' ',coalesce({NOACCESS},''),'. I emailed them the list and set a follow up in 3 days.'),'All system access confirmed.')}}</p>"
    f"<p>@{{if(greater(length(body('Find_client_row')),0),'Pipeline row moved to Onboarding.','No matching pipeline row, so I added a new one at Onboarding.')}} <a href=\"@{{{FOLDER_URL}}}\">Client folder</a></p>"
    "@{if(empty(variables('LinksNotSaved')),'',concat('<p>These uploads need saving by hand (Jotform wants a login to download them):</p><ul>',variables('LinksNotSaved'),'</ul>'))}"
    "@{if(equals(actions('Save_answers_to_client_folder')?['status'],'Succeeded'),'','<p><b>Heads up:</b> the onboarding answers file could not be saved to the client folder (it may already exist from an earlier submission).</p>')}",
    {"If_access_is_missing": ["Succeeded", "Failed", "Skipped"]})
f6["If_answers_came_through_blank"] = {"type": "If", "runAfter": {"Alert_Mitch_in_Teams": ["Succeeded", "Failed"]},
    "expression": {"equals": [f"@empty({B6})", True]},
    "actions": {"Email_Mitch_the_raw_data": email(ME, "F6 check: raw onboarding data",
        "<p>F6 couldn't read the onboarding answers. This is what Jotform sent, for Claude to look at.</p><pre>@{outputs('Raw_request')}</pre>", {})},
    "else": {"actions": {}}}
package("F6_Mediawise_Onboarding_received.zip", "F6 Mediawise Onboarding received", "Jotform onboarding form: client folder, uploads, pipeline to Onboarding, access check",
        {"manual": {"type": "Request", "kind": "Http", "inputs": {"method": "POST"}}}, f6, [SP, TM, OL])

# ---------------- F6W Onboarding from the website form (replaces the Jotform onboarding form) ----------------
# Same flow as F6. The site form posts { answers } here, and the first two steps rebuild the answers in the shape
# the Jotform version expected, so every later step is shared and unchanged.
import copy
def wo(k):
    return f"coalesce(triggerBody()?['answers']?['{k}'],'')"
_ko = "triggerBody()?['answers']?['kickoff']"
def _setp(base, pairs):
    e = base
    for k, v in pairs:
        e = f"setProperty({e},'{k}',{v})"
    return e
_obj = _setp("json('{}')", [
    ("q3_textbox1", wo("business")),
    ("q4_fullname2", _setp("json('{}')", [("first", wo("first")), ("last", wo("last"))])),
    ("q5_email3", wo("email")),
    ("q6_phone4", _setp("json('{}')", [("full", wo("mobile"))])),
    ("q7_textarea5", wo("alerts")), ("q9_checkbox7", wo("used")), ("q10_textbox8", wo("sysnames")),
    ("q12_checkbox10", wo("access")), ("q13_textarea11", wo("noaccess")), ("q15_textbox13", wo("hours")),
    ("q16_dropdown14", wo("reply")), ("q17_textarea15", wo("nums")),
    ("q22_preferredKickoff", f"if(empty({_ko}),json('{{}}'),{_setp(chr(106)+'son(' + chr(39) + '{}' + chr(39) + ')', [('year', f'substring({_ko},0,4)'), ('month', f'int(substring({_ko},5,2))'), ('day', f'int(substring({_ko},8,2))'), ('timeInput', f'substring({_ko},11,5)'), ('ampm', chr(39)+chr(39))])})"),
])
f6w = copy.deepcopy(f6)
f6w["Raw_request"]["inputs"] = "@string(triggerBody())"
f6w["Parse_Jotform_submission"]["inputs"] = "@" + _obj
package("F6W_Mediawise_Onboarding_website.zip", "F6W Mediawise Onboarding website", "Website onboarding form: client folder, pipeline to Build, access check",
        {"manual": {"type": "Request", "kind": "Http", "inputs": {"method": "POST"}}}, f6w, [SP, TM, OL])

# ---------------- F9 Results report ----------------
V9 = "body('Get_pipeline_items')?['value']"
C = lambda it, t: f"{it}?[coalesce({M}?['{t}'],'__none__')]"
today_local = f"formatDateTime(convertFromUtc(utcNow(),'{TZ}'),'yyyy-MM-dd')"
f9 = column_map_actions({})
f9["Due_for_a_report"] = {"type": "Query", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"from": f"@{V9}",
    "where": f"@and(not(empty({M}?['Notes'])),equals({C('item()','Stage')},'Live'),not(empty({C('item()','Go live date')})),lessOrEquals(formatDateTime(convertFromUtc(coalesce({C('item()','Go live date')},'2999-01-01T00:00:00Z'),'{TZ}'),'yyyy-MM-dd'),formatDateTime(addDays(convertFromUtc(utcNow(),'{TZ}'),-30),'yyyy-MM-dd')),empty({C('item()','30 day result')}),not(contains(coalesce({C('item()','Notes')},''),'[Report draft created')))"}}
f9["Ready_to_send"] = {"type": "Query", "runAfter": {"Due_for_a_report": ["Succeeded"]}, "inputs": {"from": f"@{V9}",
    "where": f"@and(not(empty({M}?['Notes'])),not(empty({C('item()','Email')})),equals({C('item()','Stage')},'Live'),not(empty({C('item()','30 day result')})),not(contains(coalesce({C('item()','Notes')},''),'[Results report sent')))"}}
f9["Get_report_template"] = sp_get_file(TEMPLATE, {"Ready_to_send": ["Succeeded"]})
f9["Template_missing_alert"] = teams("<p><b>F9 could not open the Mediawise Results Report Template.docx</b> in Documents/Templates. Report drafts are paused until it is back. Client results emails still go out.</p>", {"Get_report_template": ["Failed"]})
R = "items('For_each_report_due')"
FN = lambda it: f"if(empty(coalesce({C(it,'Client folder')},'')),{clean(it + '?[' + chr(39) + 'Title' + chr(39) + ']')},decodeUriComponent(last(split({C(it,'Client folder')},'/'))))"
RN = FN(R)
rep_name = lambda n: f"concat({n},' 30 Day Results.docx')"
d_acts, d_last, d_body = safe_fields("Draft", [("Notes", f"concat(coalesce({C(R,'Notes')},''),{NL},'[Report draft created ',{today_local},']')"), ("Next action date", local_date(2))], {"Create_report_draft": ["Succeeded"]})
d_acts["Draft_save"] = sp_update(f"{R}?['ID']", d_body, {d_last: ["Succeeded"]})
f9["For_each_report_due"] = {"type": "Foreach", "foreach": "@body('Due_for_a_report')", "runAfter": {"Get_report_template": ["Succeeded"]}, "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
    "Create_report_draft": sp_create_file(f"@concat('/Documents/Clients/',{RN})", f"@{{{rep_name(RN)}}}", "@body('Get_report_template')", {}),
    **d_acts,
    "Tell_Mitch_the_report_is_due": teams(
        f"<p><b>30 day results due: @{{{R}?['Title']}}</b></p><p>Went live @{{formatDateTime(convertFromUtc({C(R,'Go live date')},'{TZ}'),'d MMM')}}. The report draft is in their <a href=\"@{{concat('{SITE}/Documents/Clients/',encodeUriComponent({RN}))}}\">client folder</a>.</p>"
        f"<p>Baseline on file: @{{coalesce({C(R,'Baseline')},'none yet')}}</p>"
        "<p>Fill in the numbers in the report, then add a one line summary to <b>30 day result</b> on their pipeline row. The next morning it goes to the client with the report attached, the care plan offer and a review request.</p>",
        {"Draft_save": ["Succeeded"]}),
}}
S = "items('For_each_report_ready')"
SN = FN(S)
first9 = f"first(split(coalesce({C(S,'Contact name')},'there'),' '))"
care = f"if(empty(string(coalesce({C(S,'Care plan per month ex GST')},''))),'',concat(' for ',formatNumber(float({C(S,'Care plan per month ex GST')}),'C0','en-AU'),' plus GST a month'))"
if not REVIEW:
    print("note: REVIEW is empty, so F9 leaves the Google review paragraph out")
review_html = f"<p>And one favour: if you're happy with how it's going, a short <a href=\"{REVIEW}\">Google review</a> helps a small regional business like mine more than you'd think.</p>" if REVIEW else ""
body9 = (f"<p>Hi @{{{first9}}},</p><p>It's been 30 days since your new setup went live, so here's how it's tracking.</p>"
         f"<p><b>The short version:</b> @{{{C(S,'30 day result')}}}</p>"
         "<p>The full report is attached, with the before and after numbers.</p>"
         f"<p>Software changes, and automations need looking after. If you'd like me to keep an eye on it, the care plan covers monitoring, fixes when a connected app changes, small improvements each month and a report like this one@{{{care}}}. Just reply to this email and I'll set it up.</p>"
         f"{review_html}{SIG}")
s_acts, s_last, s_body = safe_fields("Sent", [("Notes", f"concat(coalesce({C(S,'Notes')},''),{NL},'[Results report sent ',{today_local},']')"), ("Next action date", local_date(7))], {"Draft_results_email": ["Succeeded"]})
s_acts["Sent_save"] = sp_update(f"{S}?['ID']", s_body, {s_last: ["Succeeded"]})
f9["For_each_report_ready"] = {"type": "Foreach", "foreach": "@body('Ready_to_send')", "runAfter": {"For_each_report_due": ["Succeeded", "Failed", "Skipped"]}, "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": {
    # The results email now goes to Mediawise Approvals, not straight to the client. The report file itself is sent by hand (the Approvals email is text only).
    "Draft_results_email": approval(C(S,'Email'), "'Your 30 day results'", body9.replace("The full report is attached, with the before and after numbers.", "I'll send the full report with the before and after numbers in a separate email."), f"{S}?['Title']", "Results", f"{S}?['ID']",
        "30 days after go live and the 30 day result is filled in. Standard results email with the care plan offer.", {}),
    **s_acts,
    "Tell_Mitch_it_went": teams(f"<p><b>30 day results email drafted for @{{{S}?['Title']}}</b></p><p>Approve it in Mediawise Approvals. The report file is in their client folder: send it to them by hand after the email goes.</p>", {"Sent_save": ["Succeeded"]}),
}}
package("F9_Mediawise_Results_report.zip", "F9 Mediawise Results report", "30 days after go live: report draft for Mitch, then the results email to the client",
        {"Recurrence": {"type": "Recurrence", "recurrence": {"frequency": "Day", "interval": 1, "schedule": {"hours": ["8"], "minutes": [20]}, "timeZone": TZ}}},
        f9, [SP, TM, OL])


# ---------------- Mediawise Jobs (client delivery list), used by F7 and F8 ----------------
JOBS = "Mediawise Jobs"
JOBS_SITE = "https://mediawisesolutions667.sharepoint.com/sites/MediawiseSolutions"   # team site, not the OneDrive site

def jobs_upsert(prefix, row, event, note, after):
    """Creates or updates the Mediawise Jobs row for one pipeline row, matched on Pipeline ID.
    row is the expression for the pipeline item. event is 'deposit', 'final' or 'golive'.
    Details already on the job are kept; blanks are filled from the pipeline. Stage never moves backwards.
    Everything sits in a Scope so a Jobs problem never blocks the Xero or pipeline steps; Mitch gets a Teams alert."""
    n = lambda x: f"{prefix}_{x}"
    jm = f"outputs('{n('map')}')"
    job = f"first(body('{n('find_job')}'))"
    old = lambda t: f"{job}?[coalesce({jm}?['{t}'],'__none__')]"
    new = lambda t: C(row, t)
    keep = lambda t, src: f"coalesce({old(t)},{new(src)})"
    today = today_local
    stage = f"coalesce({old('Stage')},'')"
    pairs = [
        ("Title", f"coalesce({job}?['Title'],{row}?['Title'])"),
        ("Pipeline ID", f"{row}?['ID']"),
        ("Offer", keep("Offer", "Offer interest")),
        ("Setup value ex GST", keep("Setup value ex GST", "Proposal value ex GST")),
        ("Care plan per month ex GST", keep("Care plan per month ex GST", "Care plan per month ex GST")),
        ("Kickoff date", keep("Kickoff date", "Kickoff date")),
        ("Client folder", keep("Client folder", "Client folder")),
        ("Notes", f"concat(coalesce({old('Notes')},''),if(empty(coalesce({old('Notes')},'')),'',{NL}),'[{note} ',{today},']')"),
    ]
    if event == "final":
        pairs += [("Stage", f"coalesce({old('Stage')},'Live')"), ("Go live date", keep("Go live date", "Go live date"))]
    else:
        past, target, action, date = {
            "deposit": ("createArray('Live','Care plan','Done')", "Build", "Start the build", today),
            "golive": ("createArray('Care plan','Done')", "Live", "Check the 30 day results",
                       f"formatDateTime(addDays(convertFromUtc(utcNow(),'{TZ}'),30),'yyyy-MM-dd')"),
        }[event]
        done = f"contains({past},{stage})"
        pairs += [("Stage", f"if({done},{old('Stage')},'{target}')"),
                  ("Next action", f"if({done},{old('Next action')},'{action}')"),
                  ("Next action date", f"if({done},{old('Next action date')},{date})")]
        if event == "golive":
            pairs.append(("Go live date", f"coalesce({old('Go live date')},{new('Go live date')},{today})"))
        else:
            pairs.append(("Go live date", keep("Go live date", "Go live date")))
    fields, last, body = safe_fields(n("fields"), pairs, {n("find_job"): ["Succeeded"]},
                                     columns=n("columns"), types=TEXT_TYPES + ("Number", "Currency"))
    save = {"type": "If", "runAfter": {}, "expression": {"greater": [f"@length(body('{n('find_job')}'))", 0]},
            "actions": {n("update_job"): sp_update(f"{job}?['ID']", body, {}, JOBS, JOBS_SITE)},
            "else": {"actions": {n("create_job"): conn(SP, "HttpRequest", {"dataset": JOBS_SITE, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{JOBS}')/items", "parameters/headers": {"Accept": "application/json;odata=nometadata", "Content-Type": "application/json;odata=nometadata"}, "parameters/body": body}, {})}}}
    inner = {
        n("columns"): sp_get(f"_api/web/lists/getbytitle('{JOBS}')/fields?$filter=Hidden eq false and ReadOnlyField eq false&$select=Title,InternalName,TypeAsString", {}, JOBS_SITE),
        n("title_to_internal_name"): {"type": "Select", "runAfter": {n("columns"): ["Succeeded"]}, "inputs": {"from": f"@body('{n('columns')}')?['value']", "select": "@concat('\"',item()?['Title'],'\":\"',item()?['InternalName'],'\"')"}},
        n("map"): {"type": "Compose", "runAfter": {n("title_to_internal_name"): ["Succeeded"]}, "inputs": f"@json(concat('{{',join(body('{n('title_to_internal_name')}'),','),'}}'))"},
        n("items"): sp_get(f"_api/web/lists/getbytitle('{JOBS}')/items?$top=5000", {n("map"): ["Succeeded"]}, JOBS_SITE),
        n("find_job"): {"type": "Query", "runAfter": {n("items"): ["Succeeded"]}, "inputs": {"from": f"@body('{n('items')}')?['value']",
            "where": f"@equals(float(coalesce(item()?[coalesce({jm}?['Pipeline ID'],'__none__')],0)),float({row}?['ID']))"}},
        **fields,
        n("if_list_is_ready"): {"type": "If", "runAfter": {last: ["Succeeded"]}, "expression": {"equals": [f"@empty({jm}?['Pipeline ID'])", False]},
            "actions": {n("if_job_exists"): save},
            "else": {"actions": {n("no_id_column_alert"): teams(f"<p><b>Mediawise Jobs was not updated for @{{{row}?['Title']}}.</b> The list has no Pipeline ID column.</p>", {})}}},
    }
    return {
        prefix: {"type": "Scope", "runAfter": after, "actions": inner},
        n("failed_alert"): teams(f"<p><b>Mediawise Jobs was not updated for @{{{row}?['Title']}}.</b> Add or fix that job row by hand. Everything else in this flow carries on as normal.</p>", {prefix: ["Failed", "TimedOut"]}),
    }


# ---------------- F11 Send approved drafts (3 Dec) ----------------
# Agents write every client-facing message into the Mediawise Approvals list (Status Pending). Nothing else may email a client.
# Mitch sets Status to Approved (send as written) or Edited (he changed FinalText first), or Rejected (reason in RejectReason).
# This flow sends Approved/Edited drafts and logs every decision in Mediawise Feedback, which the agents read to learn his preferences.
APPROVALS = "Mediawise Approvals"
APPROVALS_ID = "3c93c387-4b6f-4fff-a951-21703a54898f"   # list id (not a secret)
FEEDBACK = "Mediawise Feedback"
A = "triggerOutputs()?['body']"
A_STATUS = f"coalesce({A}?['Status']?['Value'],{A}?['Status'],'')"
A_CHANNEL = f"coalesce({A}?['Channel']?['Value'],{A}?['Channel'],'Email')"
A_AGENT = f"coalesce({A}?['Agent']?['Value'],{A}?['Agent'],'')"
A_FINAL = f"if(empty(coalesce({A}?['FinalText'],'')),coalesce({A}?['Draft'],''),{A}?['FinalText'])"
HDR = {"Accept": "application/json;odata=nometadata", "Content-Type": "application/json;odata=nometadata"}
def team_item(id_expr, body_expr, after):
    return conn(SP, "HttpRequest", {"dataset": JOBS_SITE, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{APPROVALS}')/items(@{{{id_expr}}})",
                "parameters/headers": {**HDR, "IF-MATCH": "*", "X-HTTP-Method": "MERGE"}, "parameters/body": body_expr}, after)
def feedback_row(outcome, after):
    body = {"Title": "@coalesce(" + A + "?['Title'],'')", "Client": "@coalesce(" + A + "?['Client'],'')", "Agent": "@" + A_AGENT, "Outcome": "@" + outcome,
            "Original": "@coalesce(" + A + "?['Draft'],'')", "Final": "@" + A_FINAL, "Reason": "@coalesce(" + A + "?['RejectReason'],'')"}
    return conn(SP, "HttpRequest", {"dataset": JOBS_SITE, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{FEEDBACK}')/items", "parameters/headers": HDR, "parameters/body": body}, after)
f11 = {}
f11["Decision"] = {"type": "If", "runAfter": {}, "expression": {"or": [{"equals": [f"@{A_STATUS}", "Approved"]}, {"equals": [f"@{A_STATUS}", "Edited"]}]}, "actions": {}, "else": {"actions": {}}}
send_actions = {
    "If_email": {"type": "If", "runAfter": {}, "expression": {"equals": [f"@{A_CHANNEL}", "Email"]},
        "actions": {
            "Send_to_client": email(f"@{{{A}?['ToAddress']}}", f"@{{{A}?['Subject']}}", f"@{{replace(replace({A_FINAL},decodeUriComponent('%0D%0A'),'<br>'),decodeUriComponent('%0A'),'<br>')}}", {}),
            "Mark_sent": team_item(f"{A}?['ID']", "{\"Status\":\"Sent\"}", {"Send_to_client": ["Succeeded"]}),
            "Log_feedback": feedback_row("if(equals(" + A_STATUS + ",'Approved'),'Approved unchanged','Edited')", {"Send_to_client": ["Succeeded"]}),
            "Send_failed_alert": teams(f"<p><b>Approved message to @{{{A}?['Client']}} did not send.</b> Check the Approvals list.</p>", {"Send_to_client": ["Failed", "TimedOut"]}),
            "Log_sent_email": log_hubspot(f"{A}?['ToAddress']", "''", "''", f"{A}?['Client']", "'email'", f"{A}?['Subject']", A_FINAL, "''", {"Mark_sent": ["Succeeded"]}),
        },
        "else": {"actions": {}}}}   # SMS rows are sent by F13 (needs the Mobile Message connector, so it lives in the solution)
f11["Decision"]["actions"] = send_actions
f11["Decision"]["else"]["actions"] = {"If_rejected": {"type": "If", "runAfter": {}, "expression": {"equals": [f"@{A_STATUS}", "Rejected"]}, "actions": {
    "Log_rejection": feedback_row("'Rejected'", {}),
    "Mark_declined": team_item(f"{A}?['ID']", "{\"Status\":\"Declined\"}", {"Log_rejection": ["Succeeded"]}),
    "Log_rejected": log_hubspot(f"if(equals({A_CHANNEL},'SMS'),'',{A}?['ToAddress'])", f"if(equals({A_CHANNEL},'SMS'),{A}?['ToAddress'],'')", "''", f"{A}?['Client']", "'note'",
        f"concat('Draft ',string({A}?['ID']),' rejected, not sent: ',coalesce({A}?['Subject'],''))", f"concat('Reason: ',coalesce({A}?['RejectReason'],'none given'))", "''", {"Mark_declined": ["Succeeded"]})}, "else": {"actions": {}}}}
package("F11_Mediawise_Send_approved.zip", "F11 Mediawise Send approved drafts", "Sends agent drafts Mitch has approved, and logs every decision as feedback for the agents",
        {"When_an_approval_is_created_or_modified": {"type": "OpenApiConnection", "recurrence": {"frequency": "Minute", "interval": 1}, "splitOn": "@triggerOutputs()?['body/value']",
            "runtimeConfiguration": {"concurrency": {"runs": 1}},
            "inputs": {"host": {"connectionName": SP, "operationId": "GetOnUpdatedItems", "apiId": f"/providers/Microsoft.PowerApps/apis/{SP}"}, "parameters": {"dataset": JOBS_SITE, "table": APPROVALS_ID}, "authentication": "@parameters('$authentication')"}}},
        f11, [SP, OL, TM])

# ---------------- F12 Agent gateway (3 Dec) ----------------
# The scheduled Claude agents talk to Mitch's lists only through this flow (its trigger URL is a secret, kept outside the repo).
#   {"action":"read"}  returns { pipeline, feedback, approvals } so an agent can decide what is due and what Mitch has corrected before.
#   {"action":"draft", ...} creates ONE Approvals row with Status Pending. It can never send anything: F11 only sends after Mitch approves.
def T(k, d="''"):
    return f"coalesce(triggerBody()?['{k}'],{d})"
def resp(code, body, after):
    return {"type": "Response", "kind": "Http", "runAfter": after, "inputs": {"statusCode": code, "headers": {"Content-Type": "application/json"}, "body": body}}
f12 = {"Route": {"type": "If", "runAfter": {}, "expression": {"equals": [f"@{T('action')}", "read"]}, "actions": {}, "else": {"actions": {}}}}
f12["Route"]["actions"] = {
    "Get_pipeline": sp_get(f"_api/web/lists/getbytitle('{LIST}')/items?$top=500", {}),
    "Get_feedback": sp_get(f"_api/web/lists/getbytitle('{FEEDBACK}')/items?$orderby=Id desc&$top=60", {"Get_pipeline": ["Succeeded"]}, JOBS_SITE),
    "Get_approvals": sp_get(f"_api/web/lists/getbytitle('{APPROVALS}')/items?$select=Id,Title,PipelineID,Client,Agent,Status,Created&$orderby=Id desc&$top=300", {"Get_feedback": ["Succeeded"]}, JOBS_SITE),
    "Return_data": resp(200, {"pipeline": "@body('Get_pipeline')?['value']", "feedback": "@body('Get_feedback')?['value']", "approvals": "@body('Get_approvals')?['value']"}, {"Get_approvals": ["Succeeded"]}),
    "Return_read_failed": resp(500, {"ok": False, "error": "read_failed"}, {"Get_pipeline": ["Failed", "TimedOut"], "Get_feedback": ["Failed", "TimedOut", "Skipped"], "Get_approvals": ["Failed", "TimedOut", "Skipped"]}),
}
draft_body = {"Title": "@" + T("title"), "PipelineID": "@" + T("pipelineId", "0"), "Client": "@" + T("client"), "Agent": "@" + T("agent", "'Other'"),
              "Channel": "@" + T("channel", "'Email'"), "ToAddress": "@" + T("toAddress"), "Subject": "@" + T("subject"), "Draft": "@" + T("draft"),
              "Reasoning": "@" + T("reasoning"), "Status": "Pending"}
f12["Route"]["else"]["actions"] = {
    "If_draft": {"type": "If", "runAfter": {}, "expression": {"and": [{"equals": [f"@{T('action')}", "draft"]}, {"not": {"equals": [f"@{T('draft')}", ""]}}]},
        "actions": {
            "Create_approval": conn(SP, "HttpRequest", {"dataset": JOBS_SITE, "parameters/method": "POST", "parameters/uri": f"_api/web/lists/getbytitle('{APPROVALS}')/items", "parameters/headers": HDR, "parameters/body": draft_body}, {}),
            "Return_ok": resp(200, {"ok": True, "id": "@body('Create_approval')?['Id']"}, {"Create_approval": ["Succeeded"]}),
            "Return_failed": resp(502, {"ok": False, "error": "create_failed"}, {"Create_approval": ["Failed", "TimedOut"]}),
        },
        "else": {"actions": {"Return_bad_request": resp(400, {"ok": False, "error": "bad_request"}, {})}}}}
package("F12_Mediawise_Agent_gateway.zip", "F12 Mediawise Agent gateway", "Lets the scheduled agents read the pipeline and feedback, and write Pending drafts to Approvals. Cannot send.",
        {"manual": {"type": "Request", "kind": "Http", "inputs": {"method": "POST"}}}, f12, [SP])

# ---------------- F18 Pre-call questionnaire (26 Dec) ----------------
# The /prepare/ page posts to the Pages Function functions/api/prepare.ts, which checks Turnstile and forwards
# { lead: { id, email }, answers } here. The trigger URL is a secret: Cloudflare Pages variable PREPARE_FLOW_URL
# (Production and Preview), then redeploy. The row must match the email, and the id too when the link has one
# (the email link has both; the website's thank you screen only knows the email, so the newest row with it is used).
# Answers are appended to the row's Notes and fill the matching columns; Mitch gets a Teams message.
T18 = "triggerBody()"
def pa(k):   # questionnaire answer as text
    return f"coalesce(string({T18}?['answers']?['{k}']),'')"
LEAD18 = "last(body('Find_lead'))"   # newest matching row
PREP_LABELS = [("team", "Team size"), ("calls_missed", "Calls unanswered a week"), ("reply_speed", "Web or email reply speed"),
    ("retype_details", "Retypes client details"), ("accounting", "Accounting software"), ("accounting_which", "Which software"),
    ("f1_afterhours", "Auto reply after hours"), ("f1_logged", "Enquiries logged in one place"),
    ("quote_time", "Time to send a quote"), ("f2_template", "Quotes from a template"), ("f2_visit", "Quotes need a visit first"),
    ("invoice_chasing", "Overdue invoices chased"), ("f3_overdue", "Invoices unpaid past 30 days"),
    ("f4_email", "New starters fill in paper or emailed forms"), ("f4_agreement", "Staff tickets or licences to track"),
    ("know_numbers", "Knows last week's numbers"), ("f5_one_place", "Numbers tracked in one place"), ("f5_others", "Others need the numbers")]
PREP_SOURCES = f"join(coalesce({T18}?['answers']?['sources'],json('[]')),'; ')"
PREP_TEXT = ("concat(if(empty(" + PREP_SOURCES + "),'',concat('Enquiries come from: '," + PREP_SOURCES + ",decodeUriComponent('%0A')))," +
    ",".join(f"if(empty({pa(k)}),'',concat('{lbl.replace(chr(39), chr(39) * 2)}: ',{pa(k)},decodeUriComponent('%0A')))" for k, lbl in PREP_LABELS) + ")")
f18 = column_map_actions({})
f18["Find_lead"] = {"type": "Query", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
    "where": f"@and(or(empty(string(coalesce({T18}?['lead']?['id'],''))),equals(string(item()?['ID']),string({T18}?['lead']?['id']))),equals(toLower(trim(coalesce(item()?[coalesce({M}?['Email'],'__none__')],''))),toLower(trim(coalesce({T18}?['lead']?['email'],'')))),not(empty(trim(coalesce({T18}?['lead']?['email'],'')))))"}}
f18_save = sp_update_safe("Prep", f"{LEAD18}?['ID']", [
    ("Notes", f"concat(coalesce({LEAD18}?[coalesce({M}?['Notes'],'__none__')],''),decodeUriComponent('%0A%0A'),'Pre-call questionnaire, ',formatDateTime(convertFromUtc(utcNow(),'{TZ}'),'d MMM yyyy h:mm tt'),':',decodeUriComponent('%0A'),{PREP_TEXT})"),
    ("Team size", pa("team")), ("Enquiry sources", PREP_SOURCES), ("Quote time", pa("quote_time")), ("Invoice chasing", pa("invoice_chasing")),
    ("Accounting software", pa("accounting")), ("Retype details", pa("retype_details")), ("Know numbers", pa("know_numbers")),
], {})
f18["If_lead_found"] = {"type": "If", "runAfter": {"Find_lead": ["Succeeded"]},
    "expression": {"greater": ["@length(body('Find_lead'))", 0]},
    "actions": {
        **f18_save,
        "Tell_Mitch": teams(f"<p><b>Pre-call questionnaire in: @{{{LEAD18}?['Title']}}</b></p><p>The answers are in the pipeline row's Notes, ready for your 20 minute chat.</p>", {"Prep_save": ["Succeeded"]}),
        "Log_answers": log_hubspot(f"{T18}?['lead']?['email']", "''", f"{LEAD18}?[coalesce({M}?['Contact name'],'__none__')]", f"{LEAD18}?['Title']", "'note'", "'Pre-call questionnaire answers'", PREP_TEXT, "''", {"Prep_save": ["Succeeded"]}),
        "Return_ok": resp(200, {"ok": True}, {"Prep_save": ["Succeeded"]}),
        "Return_save_failed": resp(502, {"ok": False, "error": "save_failed"}, {"Prep_save": ["Failed", "TimedOut"]}),
    },
    "else": {"actions": {"Return_no_match": resp(404, {"ok": False, "error": "no_match"}, {})}}}
package("F18_Mediawise_Precall_questionnaire.zip", "F18 Mediawise Pre-call questionnaire", "Saves answers from the website pre-call questionnaire (/prepare/) to the matching pipeline row and tells Mitch in Teams",
        {"manual": {"type": "Request", "kind": "Http", "inputs": {"method": "POST"}}}, f18, [SP, TM])

# ---------------- Xero flows (F4, F7, F8): only with --xero ----------------
if ARGS.xero:
    exec(compile(open(os.path.join(HERE, "xero_flows.py")).read(), "xero_flows.py", "exec"), globals())
    exec(compile(open(os.path.join(HERE, "sms_alerts.py")).read(), "sms_alerts.py", "exec"), globals())
    exec(compile(open(os.path.join(HERE, "hubspot_flows.py")).read(), "hubspot_flows.py", "exec"), globals())
    exec(compile(open(os.path.join(HERE, "agent_flows.py")).read(), "agent_flows.py", "exec"), globals())
    exec(compile(open(os.path.join(HERE, "solution.py")).read(), "solution.py", "exec"), globals())
else:
    print("note: F4, F7, F8 not built (they need the Xero connector). Use --xero once it is connected.")
