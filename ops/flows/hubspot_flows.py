# =====================================================================================================
# HUBSPOT LOGGING (29 Dec): F24 Log to HubSpot, F25 Approvals to HubSpot, F26 Pipeline to HubSpot.
# Run by build.py with --xero, after sms_alerts.py and before solution.py, so all three go in the solution.
# Power Automate still does the work. HubSpot is where each prospect's history lives, and only Power Automate writes it:
# HubSpot never writes back into a list or a flow.
#
# F24 is a child flow (like F20). Callers use log_hubspot() (build.py). It answers at once, so the caller never waits.
#     It finds the contact by email, then by mobile. With an email and no contact it makes the contact, linked to its
#     company (found by email domain or business name, made if missing). Then it logs one thing on the contact:
#       note | email | sms_out | sms_in          a note, a sent email, or a text (out or in)
#       stage                                    a Pipeline stage change: contact property pipeline_stage, lifecycle stage,
#                                                the company's Outreach status, and a note. Nothing when the stage is unchanged.
#     Without an email it only logs on a contact that already exists. It never makes one from a mobile alone.
# F25 watches Mediawise Approvals for new rows: every draft waiting for approval becomes a note on the contact.
#     The deposit email F15 drafts after an accept is approved here automatically (Mitch, 29 Dec: send it straight away).
#     F25 never writes to a row otherwise, so it can't make F11 or F13 send twice.
# F26 watches the Pipeline: every new or changed row keeps the HubSpot contact and its stage up to date.
# Sent emails and texts are logged by F11, F13 and F3 when they send. Inbound texts by F21. Questionnaire answers by F18.
#
# HubSpot calls go through the custom connector "HubSpot Mediawise" (ops/hubspot/hubspot.swagger.json), the same one F23 uses.
# Contact property pipeline_stage (single line text) must exist in HubSpot.
# =====================================================================================================

FREE_MAIL = ["gmail.com", "googlemail.com", "outlook.com", "outlook.com.au", "hotmail.com", "hotmail.com.au", "live.com", "live.com.au",
             "yahoo.com", "yahoo.com.au", "icloud.com", "me.com", "mac.com", "bigpond.com", "bigpond.net.au", "optusnet.com.au", "iinet.net.au", "tpg.com.au"]

def hs(op, params, after, retry=True):
    a = conn(HS, op, params, after)
    if not retry:
        a["inputs"]["retryPolicy"] = {"type": "none"}   # a retried create could make a second record
    return a

I24 = "triggerBody()"
EM24 = f"toLower(trim(coalesce({I24}?['text'],'')))"
_m = f"replace(replace(replace(replace(replace(string(coalesce({I24}?['text_1'],'')),' ',''),'-',''),'(',''),')',''),'+','')"
MOB61 = f"if(startsWith({_m},'0'),concat('61',substring({_m},1)),{_m})"
MOB_OK = f"and(startsWith(outputs('Mobile_61'),'614'),equals(length(outputs('Mobile_61')),11))"
NAME24 = f"trim(coalesce({I24}?['text_2'],''))"
BIZ24 = f"trim(coalesce({I24}?['text_3'],''))"
KIND24 = f"toLower(coalesce({I24}?['text_4'],'note'))"
SUBJ24 = f"coalesce({I24}?['text_5'],'')"
BODY24 = f"coalesce({I24}?['text_6'],'')"
STAGE24 = f"trim(coalesce({I24}?['text_7'],''))"
FOUND = "first(coalesce(body('Find_contact')?['results'],json('[]')))"
DOMAIN = "outputs('Email_domain')"
COMPANY_DOMAIN_OK = f"and(not(empty({DOMAIN})),not(contains(createArray({','.join(repr(x) for x in FREE_MAIL)}),{DOMAIN})))"
CID, COID, OLDSTAGE = "variables('ContactId')", "variables('CompanyId')", "variables('OldStage')"
NOW = "utcNow()"

def _html(x):
    """Plain text to safe HTML for a HubSpot note."""
    return f"replace(replace(replace(replace(replace({x},'&','&amp;'),'<','&lt;'),'>','&gt;'),decodeUriComponent('%0D%0A'),'<br>'),decodeUriComponent('%0A'),'<br>')"

def _assoc_expr(contact_type, company_type):
    head = "[{\"to\":{\"id\":\""
    mid = "\"},\"types\":[{\"associationCategory\":\"HUBSPOT_DEFINED\",\"associationTypeId\":"
    return (f"json(concat('{head}',{CID},'{mid}{contact_type}}}]}}',"
            f"if(empty({COID}),'',concat(',{head[1:]}',{COID},'{mid}{company_type}}}]}}')),']'))")

def _props(pairs):
    e = "json('{}')"
    for k, v in pairs:
        e = f"setProperty({e},'{k}',{v})"
    return e

def _activity(name, op, props_expr, ctype, cotype):
    """One logged activity on the contact (and its company), never retried so it can't log twice."""
    return hs(op, {"body": f"@setProperty(setProperty(json('{{}}'),'properties',{props_expr}),'associations',{_assoc_expr(ctype, cotype)})"}, {}, retry=False)

NOTE_HTML = f"concat(if(empty({SUBJ24}),'',concat('<b>',{_html(SUBJ24)},'</b><br>')),{_html(BODY24)})"
LIFECYCLE = (f"if(contains(createArray('Won','Onboarding','Build','Live','Care plan'),{STAGE24}),'customer',"
             f"if(equals({STAGE24},'Proposal sent'),'opportunity',if(equals({STAGE24},'Discovery booked'),'salesqualifiedlead',"
             f"if(contains(createArray('New lead','Contacted','Nurture'),{STAGE24}),'lead',''))))")
OUTREACH = (f"if(contains(createArray('New lead','Contacted','Nurture'),{STAGE24}),'Replied',if(contains(createArray('Discovery booked','Proposal sent','Won','Onboarding','Build','Live','Care plan'),{STAGE24}),'Booked',"
            f"if(equals({STAGE24},'Lost'),'Passed','')))")
EMAIL_PROPS = _props([("hs_timestamp", NOW), ("hs_email_direction", "'EMAIL'"), ("hs_email_status", "'SENT'"), ("hs_email_subject", SUBJ24),
                      ("hs_email_headers", f"concat('{{\"from\":{{\"email\":\"{SENDER or ME}\",\"firstName\":\"Mitch\",\"lastName\":\"Harris\"}},\"to\":[{{\"email\":\"',{EM24},'\"}}]}}')")])
EMAIL_PROPS = f"setProperty({EMAIL_PROPS},if(startsWith(trim({BODY24}),'<'),'hs_email_html','hs_email_text'),{BODY24})"
SMS_BODY = f"concat(if(equals({KIND24},'sms_in'),'Text from them: ','Text sent: '),{BODY24})"

name_first = f"if(contains({NAME24},' '),substring({NAME24},0,indexOf({NAME24},' ')),{NAME24})"
name_last = f"if(contains({NAME24},' '),trim(substring({NAME24},add(indexOf({NAME24},' '),1))),'')"
contact_props = _props([("email", EM24), ("firstname", name_first), ("lastname", name_last), ("company", BIZ24)])
contact_props = f"if({MOB_OK},setProperty({contact_props},'mobilephone',concat('+',outputs('Mobile_61'))),{contact_props})"
contact_assoc = (f"if(empty({COID}),json('[]'),json(concat('[{{\"to\":{{\"id\":\"',{COID},'\"}},\"types\":[{{\"associationCategory\":\"HUBSPOT_DEFINED\",\"associationTypeId\":1}}]}}]')))")
company_props = f"if({COMPANY_DOMAIN_OK},setProperty(setProperty(json('{{}}'),'name',if(empty({BIZ24}),{DOMAIN},{BIZ24})),'domain',{DOMAIN}),setProperty(json('{{}}'),'name',{BIZ24}))"

f24 = {
    "Respond_to_the_caller": {"type": "Response", "kind": "PowerApp", "runAfter": {},
        "inputs": {"statusCode": 200, "body": {"queued": "yes"},
                   "schema": {"type": "object", "properties": {"queued": {"title": "queued", "type": "string", "x-ms-dynamically-added": True}}}}},
    "Mobile_61": {"type": "Compose", "runAfter": {"Respond_to_the_caller": ["Succeeded"]}, "inputs": "@" + MOB61},
    "Email_domain": {"type": "Compose", "runAfter": {"Mobile_61": ["Succeeded"]}, "inputs": f"@if(contains({EM24},'@'),last(split({EM24},'@')),'')"},
    "Find_contact": hs("SearchContacts", {"body": {"filterGroups": [
            {"filters": [{"propertyName": "email", "operator": "EQ", "value": f"@{{if(empty({EM24}),'no-email@none.invalid',{EM24})}}"}]},
            {"filters": [{"propertyName": "mobilephone", "operator": "EQ", "value": f"@{{if({MOB_OK},concat('+',outputs('Mobile_61')),'+0')}}"}]}],
        "properties": ["email", "pipeline_stage", "associatedcompanyid"], "limit": 1}}, {"Email_domain": ["Succeeded"]}),
    "Init_contact": {"type": "InitializeVariable", "runAfter": {"Find_contact": ["Succeeded"]}, "inputs": {"variables": [
        {"name": "ContactId", "type": "string", "value": f"@{{coalesce({FOUND}?['id'],'')}}"}]}},
    "Init_company": {"type": "InitializeVariable", "runAfter": {"Init_contact": ["Succeeded"]}, "inputs": {"variables": [
        {"name": "CompanyId", "type": "string", "value": f"@{{coalesce({FOUND}?['properties']?['associatedcompanyid'],'')}}"}]}},
    "Init_old_stage": {"type": "InitializeVariable", "runAfter": {"Init_company": ["Succeeded"]}, "inputs": {"variables": [
        {"name": "OldStage", "type": "string", "value": f"@{{coalesce({FOUND}?['properties']?['pipeline_stage'],'')}}"}]}},
    "If_new_contact": {"type": "If", "runAfter": {"Init_old_stage": ["Succeeded"]},
        "expression": {"and": [{"equals": [f"@empty({CID})", True]}, {"equals": [f"@contains({EM24},'@')", True]}]},
        "actions": {
            "Find_company": hs("SearchCompanies", {"body": {"filterGroups": [
                    {"filters": [{"propertyName": "domain", "operator": "EQ", "value": f"@{{if({COMPANY_DOMAIN_OK},{DOMAIN},'none.invalid')}}"}]},
                    {"filters": [{"propertyName": "name", "operator": "EQ", "value": f"@{{if(empty({BIZ24}),'__none__',{BIZ24})}}"}]}],
                "properties": ["name", "domain"], "limit": 1}}, {}),
            "Set_company": {"type": "SetVariable", "runAfter": {"Find_company": ["Succeeded"]},
                "inputs": {"name": "CompanyId", "value": "@{coalesce(first(coalesce(body('Find_company')?['results'],json('[]')))?['id'],'')}"}},
            "If_no_company": {"type": "If", "runAfter": {"Set_company": ["Succeeded"]},
                "expression": {"and": [{"equals": [f"@empty({COID})", True]}, {"equals": [f"@or(not(empty({BIZ24})),{COMPANY_DOMAIN_OK})", True]}]},
                "actions": {
                    "Create_company": hs("CreateCompany", {"body": "@" + f"setProperty(json('{{}}'),'properties',{company_props})"}, {}, retry=False),
                    "Set_new_company": {"type": "SetVariable", "runAfter": {"Create_company": ["Succeeded"]}, "inputs": {"name": "CompanyId", "value": "@{coalesce(body('Create_company')?['id'],'')}"}}},
                "else": {"actions": {}}},
            "Create_contact": hs("CreateContact", {"body": "@" + f"setProperty(setProperty(json('{{}}'),'properties',{contact_props}),'associations',{contact_assoc})"},
                {"If_no_company": ["Succeeded", "Failed", "Skipped"]}, retry=False),
            "Set_new_contact": {"type": "SetVariable", "runAfter": {"Create_contact": ["Succeeded"]}, "inputs": {"name": "ContactId", "value": "@{coalesce(body('Create_contact')?['id'],'')}"}},
            # HubSpot answers 409 "Contact already exists. Existing ID: 123" when its search had not caught up yet.
            "Set_existing_contact": {"type": "SetVariable", "runAfter": {"Create_contact": ["Failed"]},
                "inputs": {"name": "ContactId", "value": "@{if(contains(string(coalesce(body('Create_contact')?['message'],'')),'Existing ID: '),trim(last(split(string(body('Create_contact')?['message']),'Existing ID: '))),'')}"}},
        },
        "else": {"actions": {}}},
}

stage_actions = {
    "Save_stage": hs("UpdateContact", {"contactId": f"@{CID}", "body": {"properties": {"pipeline_stage": f"@{STAGE24}"}}}, {}),
    # HubSpot only moves a lifecycle stage forward, so a step back (Nurture after a booking) is refused. That's fine.
    "If_lifecycle": {"type": "If", "runAfter": {"Save_stage": ["Succeeded", "Failed"]}, "expression": {"equals": [f"@empty({LIFECYCLE})", False]},
        "actions": {"Save_lifecycle": hs("UpdateContact", {"contactId": f"@{CID}", "body": {"properties": {"lifecyclestage": f"@{LIFECYCLE}"}}}, {})},
        "else": {"actions": {}}},
    "If_outreach": {"type": "If", "runAfter": {"If_lifecycle": ["Succeeded", "Failed", "Skipped"]},
        "expression": {"and": [{"equals": [f"@empty({COID})", False]}, {"equals": [f"@empty({OUTREACH})", False]}]},
        "actions": {"Save_outreach": hs("UpdateCompany", {"companyId": f"@{COID}", "body": {"properties": {"outreach_status": f"@{OUTREACH}"}}}, {})},
        "else": {"actions": {}}},
    "Stage_note": {**_activity("Stage_note", "CreateNote", _props([("hs_timestamp", NOW),
        ("hs_note_body", f"concat('<b>Pipeline stage: ',{_html(STAGE24)},'</b>',if(empty({BODY24}),'',concat('<br>',{_html(BODY24)})))")]), 202, 190),
        "runAfter": {"If_outreach": ["Succeeded", "Failed", "Skipped"]}},
}
f24["If_have_contact"] = {"type": "If", "runAfter": {"If_new_contact": ["Succeeded", "Failed", "Skipped"]},
    "expression": {"equals": [f"@empty({CID})", False]},
    "actions": {"By_kind": {"type": "Switch", "runAfter": {}, "expression": f"@{KIND24}", "cases": {
        "Note": {"case": "note", "actions": {"Log_note": _activity("Log_note", "CreateNote", _props([("hs_timestamp", NOW), ("hs_note_body", NOTE_HTML)]), 202, 190)}},
        "Email": {"case": "email", "actions": {"Log_email": _activity("Log_email", "CreateEmail", EMAIL_PROPS, 198, 186)}},
        "Sms_out": {"case": "sms_out", "actions": {"Log_text_out": _activity("Log_text_out", "CreateCommunication",
            _props([("hs_timestamp", NOW), ("hs_communication_channel_type", "'SMS'"), ("hs_communication_logged_from", "'CRM'"), ("hs_communication_body", SMS_BODY)]), 81, 87)}},
        "Sms_in": {"case": "sms_in", "actions": {"Log_text_in": _activity("Log_text_in", "CreateCommunication",
            _props([("hs_timestamp", NOW), ("hs_communication_channel_type", "'SMS'"), ("hs_communication_logged_from", "'CRM'"), ("hs_communication_body", SMS_BODY)]), 81, 87)}},
        "Stage": {"case": "stage", "actions": {"If_stage_changed": {"type": "If", "runAfter": {},
            "expression": {"and": [{"equals": [f"@empty({STAGE24})", False]}, {"not": {"equals": [f"@{STAGE24}", f"@{OLDSTAGE}"]}}]},
            "actions": stage_actions, "else": {"actions": {}}}}},
    }, "default": {"actions": {}}}},
    "else": {"actions": {}}}

_f24_inputs = [("text", "Email", "Their email address"), ("text_1", "Mobile", "Their mobile, any format"), ("text_2", "Name", "Contact name"),
               ("text_3", "Business", "Business name"), ("text_4", "Kind", "note, email, sms_out, sms_in or stage"), ("text_5", "Subject", "Subject or heading"),
               ("text_6", "Body", "The message, the draft or the note"), ("text_7", "Stage", "Pipeline stage, for kind stage")]
package("xero/F24_Mediawise_Log_to_HubSpot.zip", F24_NAME, "Child flow: finds or makes the HubSpot contact and logs a note, an email, a text or a stage change on it. Called by F3, F11, F13, F18, F21, F25, F26",
        {"manual": {"type": "Request", "kind": "Button", "inputs": {"schema": {"type": "object", "properties": {
            k: {"title": t, "type": "string", "x-ms-dynamically-added": True, "description": d, "x-ms-content-hint": "TEXT"} for k, t, d in _f24_inputs},
            "required": []}}}},
        f24, [HS])

# ---------------- F25 Approvals to HubSpot ----------------
A25 = "triggerOutputs()?['body']"
CH25 = f"coalesce({A25}?['Channel']?['Value'],{A25}?['Channel'],'Email')"
DRAFT25 = f"coalesce({A25}?['Draft'],'')"
DEPOSIT_SUBJECT = "Thanks, next step: your deposit"
f25 = {
    "Log_draft": log_hubspot(f"if(equals({CH25},'Email'),coalesce({A25}?['ToAddress'],''),'')", f"if(equals({CH25},'SMS'),coalesce({A25}?['ToAddress'],''),'')",
        "''", f"coalesce({A25}?['Client'],'')", "'note'",
        f"concat('Draft ',string({A25}?['ID']),' waiting for your approval (',{CH25},'): ',coalesce({A25}?['Subject'],''))",
        f"concat({DRAFT25},decodeUriComponent('%0A%0A'),'Why: ',coalesce({A25}?['Reasoning'],''))", "''", {}),
    # 29 Dec (Mitch chose this): the deposit email that F15 drafts after an accept goes straight out, so F11 sends it.
    "If_deposit_email": {"type": "If", "runAfter": {},
        "expression": {"and": [{"equals": [f"@coalesce({A25}?['Subject'],'')", DEPOSIT_SUBJECT]},
                               {"equals": [f"@coalesce({A25}?['Status']?['Value'],{A25}?['Status'],'')", "Pending"]}]},
        "actions": {"Approve_deposit_email": team_item(f"{A25}?['ID']", "{\"Status\":\"Approved\"}", {})}, "else": {"actions": {}}},
}
package("xero/F25_Mediawise_Approvals_to_HubSpot.zip", "F25 Mediawise Approvals to HubSpot", "Every new draft in Mediawise Approvals becomes a note on the HubSpot contact. Sends the post-accept deposit email straight away.",
        {"When_an_approval_is_created": {"type": "OpenApiConnection", "recurrence": {"frequency": "Minute", "interval": 1}, "splitOn": "@triggerOutputs()?['body/value']",
            "inputs": {"host": {"connectionName": SP, "operationId": "GetOnNewItems", "apiId": f"/providers/Microsoft.PowerApps/apis/{SP}"}, "parameters": {"dataset": JOBS_SITE, "table": APPROVALS_ID}, "authentication": "@parameters('$authentication')"}}},
        f25, [SP])

# ---------------- F26 Pipeline to HubSpot ----------------
T26 = "triggerOutputs()?['body']"
def _choice(x):
    return f"coalesce({x}?['Value'],{x})"
STAGE26 = _choice(col(T26, "Stage"))
DISC26 = col(T26, "Discovery date")
EXTRA26 = (f"if(equals({STAGE26},'Discovery booked'),if(empty({DISC26}),'Discovery call booked.',concat('Discovery call: ',formatDateTime(convertFromUtc({DISC26},'{TZ}'),'dddd d MMMM, h:mm tt'))),"
           f"if(contains(createArray('New lead','Contacted'),{STAGE26}),concat('Fix first: ',coalesce({col(T26, 'Biggest time drain')},'not given'),'. Source: ',coalesce({col(T26, 'Source')},'not given'),'.'),''))")
f26 = column_map_actions({})
f26.pop("Get_pipeline_items")
f26["If_contactable"] = {"type": "If", "runAfter": {"Column_map": ["Succeeded"]},
    "expression": {"or": [{"equals": [f"@contains(coalesce({col(T26, 'Email')},''),'@')", True]}, {"equals": [f"@empty(coalesce({col(T26, 'Mobile')},''))", False]}]},
    "actions": {"Sync_contact": log_hubspot(col(T26, "Email"), col(T26, "Mobile"), col(T26, "Contact name"), f"{T26}?['Title']", "'stage'", "''", EXTRA26, STAGE26, {})},
    "else": {"actions": {}}}
package("xero/F26_Mediawise_Pipeline_to_HubSpot.zip", "F26 Mediawise Pipeline to HubSpot", "Every new or changed Pipeline row keeps the HubSpot contact, lifecycle stage and Outreach status up to date, with a note on each stage change",
        {"When_a_pipeline_item_is_created_or_modified": {"type": "OpenApiConnection", "recurrence": {"frequency": "Minute", "interval": 3}, "splitOn": "@triggerOutputs()?['body/value']",
            "runtimeConfiguration": {"concurrency": {"runs": 1}},
            "inputs": {"host": {"connectionName": SP, "operationId": "GetOnUpdatedItems", "apiId": f"/providers/Microsoft.PowerApps/apis/{SP}"}, "parameters": {"dataset": SITE, "table": LIST_GUID}, "authentication": "@parameters('$authentication')"}}},
        f26, [SP])
