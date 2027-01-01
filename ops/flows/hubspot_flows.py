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

name_first = f"first(split(trim({NAME24}),' '))"
name_last = f"trim(join(skip(split(trim({NAME24}),' '),1),' '))"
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
           f"if(contains(createArray('New lead','Contacted'),{STAGE26}),concat('Fix first: ',coalesce({col(T26, 'Biggest time drain')},'not given'),'. Source: ',coalesce({_choice(col(T26, 'Source'))},'not given'),'.'),''))")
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

# ---------------- F27 Chat booked in HubSpot, F28 Chat reminder (31 Dec) ----------------
# F27 replaces F3 once the website books through HubSpot meetings ("20 Min Discovery", meetings-ap1.hubspot.com/mws/20-min-discovery).
# Every 5 minutes it reads meetings booked on a HubSpot scheduling page in the last hour, so a failed run or a booking that
# reached HubSpot's search late is picked up by a later run. The contact's deals in "Mediawise journey" make it run once:
#   no deal, or the newest is Lost      -> a new deal at Chat booked (Deal source Booked call, Offer from their "Fix first" answer)
#   newest is New lead, Contacted, Nurture -> moved to Chat booked
#   anything else (Chat booked or later) -> already handled, or an existing client: left alone
# Only a booking that makes or moves a deal tells Mitch (Teams card and text with the booking answers). Runs one at a time.
# F28 reminds Mitch 30 minutes before every chat booked on a scheduling page that isn't cancelled (Teams and a text).
# Nothing goes to the prospect: HubSpot sends its own confirmation and reminders, and the questionnaire is on the booking form.
PIPELINE_ID = "default"
PRE_STAGES = ["4396738030", "4396738031", "4396738032"]   # New lead, Contacted, Nurture
CHAT_BOOKED = "appointmentscheduled"
BOOKING_SOURCES = ["MEETINGS_PUBLIC", "MEETINGS_EMBEDDED"]
def _ms(x):
    return f"string(div(sub(ticks({x}),621355968000000000),10000))"
RUN_AT = "coalesce(trigger()?['scheduledTime'],utcNow())"
B27 = "body('Get_booking')"
C27 = "body('Get_contact')?['properties']"
CID27 = f"string(first(coalesce({B27}?['associations']?['contacts']?['results'],json('[]')))?['id'])"
COID27 = "string(coalesce(first(coalesce(body('Get_contact')?['associations']?['companies']?['results'],json('[]')))?['id'],''))"
START27 = f"{B27}?['properties']?['hs_meeting_start_time']"
NAME27 = f"trim(concat(coalesce({C27}?['firstname'],''),' ',coalesce({C27}?['lastname'],'')))"
BIZ27 = f"coalesce({C27}?['company'],'')"
WHO27 = f"if(empty({BIZ27}),{NAME27},concat({NAME27},', ',{BIZ27}))"
WHEN27 = f"formatDateTime(convertFromUtc({START27},'{TZ}'),'dddd d MMMM, h:mm tt')"
LABELS = {
    "fix_first": {"never_miss_an_enquiry": "Never miss an enquiry", "quotes_same_day": "Quotes out the same day", "get_paid_faster": "Get paid faster",
                  "onboarding_on_autopilot": "Onboarding on autopilot", "monday_morning_numbers": "Monday morning numbers", "not_sure_yet": "Not sure yet"},
    "team_size": {"just_me": "Just me", "2_to_5": "2 to 5", "6_to_15": "6 to 15", "16_or_more": "16 or more"},
    "quote_turnaround": {"same_day": "Same day", "1_to_2_days": "1 to 2 days", "3_to_7_days": "3 to 7 days", "more_than_a_week": "More than a week", "not_applicable": "They don't send quotes"},
    "invoice_chasing": {"automatically": "Automatically", "by_hand": "By hand when they remember", "bookkeeper": "A bookkeeper does it", "problem": "It's a problem", "not_applicable": "Not applicable"},
    "accounting_software": {"xero": "Xero", "myob": "MYOB", "quickbooks": "QuickBooks", "other": "Other", "none": "None yet"},
}
OFFER_OF = {"never_miss_an_enquiry": "01_never_miss_an_enquiry", "quotes_same_day": "02_quotes_same_day", "get_paid_faster": "03_get_paid_faster",
            "onboarding_on_autopilot": "04_onboarding_on_autopilot", "monday_morning_numbers": "05_monday_morning_numbers"}
def _label(prop):
    j = json.dumps(LABELS[prop]).replace("'", "''")
    return f"coalesce(json('{j}')?[coalesce({C27}?['{prop}'],'_')],'not given')"
_src = f"coalesce({C27}?['enquiry_sources'],'')"
for k, v in [("phone_calls", "phone calls"), ("website_form", "website form"), ("social_media", "social media"), (";", ", ")]:
    _src = f"replace({_src},'{k}','{v}')"
SOURCES27 = f"if(empty({_src}),'not given',{_src})"
OFFER27 = f"coalesce(json('{json.dumps(OFFER_OF)}')?[coalesce({C27}?['fix_first'],'_')],'')"
ANSWERS_HTML = (f"concat('Fix first: ',{_label('fix_first')},'<br>Team: ',{_label('team_size')},'<br>Enquiries come from: ',{SOURCES27},"
                f"'<br>Quotes take: ',{_label('quote_turnaround')},'<br>Invoices chased: ',{_label('invoice_chasing')},'<br>Accounting: ',{_label('accounting_software')})")
CONTACT_LINE = f"concat(coalesce({C27}?['mobilephone'],{C27}?['phone'],'no mobile'),' | ',coalesce({C27}?['email'],''))"
CONTACT_LINK = f"concat('https://app-ap1.hubspot.com/contacts/444059314/record/0-1/',{CID27})"
LATEST_DEAL = "first(coalesce(body('Find_deals')?['results'],json('[]')))"
LATEST_STAGE = f"coalesce({LATEST_DEAL}?['properties']?['dealstage'],'')"
deal_props = (f"setProperty(setProperty(setProperty(setProperty(json('{{}}'),'dealname',concat(if(empty({BIZ27}),{NAME27},{BIZ27}),' discovery chat')),"
              f"'pipeline','{PIPELINE_ID}'),'dealstage','{CHAT_BOOKED}'),'deal_source','booked_call')")
deal_props = f"if(empty({OFFER27}),{deal_props},setProperty({deal_props},'offer',{OFFER27}))"
_atype = "\"},\"types\":[{\"associationCategory\":\"HUBSPOT_DEFINED\",\"associationTypeId\":"
deal_assoc = (f"json(concat('[{{\"to\":{{\"id\":\"',{CID27},'{_atype}3}}]}}',"
              f"if(empty({COID27}),'',concat(',{{\"to\":{{\"id\":\"',{COID27},'{_atype}5}}]}}')),']'))")
MEET_PROPS = "hs_meeting_title,hs_meeting_start_time,hs_meeting_end_time,hs_meeting_outcome,hs_meeting_location,hs_meeting_external_url"
CONTACT_PROPS = "firstname,lastname,email,mobilephone,phone,company,fix_first,team_size,enquiry_sources,quote_turnaround,invoice_chasing,accounting_software"
JOIN27 = f"coalesce({B27}?['properties']?['hs_meeting_external_url'],{B27}?['properties']?['hs_meeting_location'],'')"
HAS_CONTACT = {"and": [{"not": {"equals": [f"@{CID27}", ""]}}, {"not": {"equals": [f"@{CID27}", "null"]}}]}

def _read_booking(loop):
    return {
        "Get_booking": hs("GetMeeting", {"meetingId": f"@{{items('{loop}')?['id']}}", "properties": MEET_PROPS, "associations": "contacts"}, {}),
        "Get_contact": hs("GetContact", {"contactId": f"@{{{CID27}}}", "associations": "companies", "properties": CONTACT_PROPS}, {"Get_booking": ["Succeeded"]}),
    }

def _search_bookings(name, start_prop, low, high, extra=()):
    rng = [{"propertyName": start_prop, "operator": "GTE", "value": f"@{{{_ms(low)}}}"},
           {"propertyName": start_prop, "operator": "LT", "value": f"@{{{_ms(high)}}}"}, *extra]
    # Chats booked by the website chat agent (F30, scheduler API on mws/20-min-discovery-chat) arrive with source INTEGRATION
    # and HubSpot's standard title "... x Mediawise Solutions | Discovery Call", so they are picked up by the word Discovery in that title.
    return hs("SearchMeetings", {"body": {"filterGroups": [
            {"filters": [{"propertyName": "hs_meeting_source", "operator": "IN", "values": BOOKING_SOURCES}, *rng]},
            {"filters": [{"propertyName": "hs_meeting_source", "operator": "EQ", "value": "INTEGRATION"},
                         {"propertyName": "hs_meeting_title", "operator": "CONTAINS_TOKEN", "value": "Discovery"}, *rng]}],
        "properties": ["hs_meeting_title", "hs_meeting_start_time"], "limit": 100}}, {})

# ---- F27 ----
f27_book = _read_booking("For_each_booking")
f27_book["If_booked_by_a_contact"] = {"type": "If", "runAfter": {"Get_contact": ["Succeeded", "Failed"]}, "expression": HAS_CONTACT,
    "actions": {
        "Find_deals": hs("SearchDeals", {"body": {"filterGroups": [{"filters": [
                {"propertyName": "associations.contact", "operator": "EQ", "value": f"@{{{CID27}}}"},
                {"propertyName": "pipeline", "operator": "EQ", "value": PIPELINE_ID}]}],
            "properties": ["dealname", "dealstage"], "sorts": [{"propertyName": "createdate", "direction": "DESCENDING"}], "limit": 1}}, {}),
        "By_latest_deal": {"type": "If", "runAfter": {"Find_deals": ["Succeeded"]},
            "expression": {"or": [{"equals": [f"@{LATEST_STAGE}", ""]}, {"equals": [f"@{LATEST_STAGE}", "closedlost"]},
                                  {"contains": [f"@createArray({','.join(repr(x) for x in PRE_STAGES)})", f"@{LATEST_STAGE}"]}]},
            "actions": {
                "If_deal_to_move": {"type": "If", "runAfter": {},
                    "expression": {"contains": [f"@createArray({','.join(repr(x) for x in PRE_STAGES)})", f"@{LATEST_STAGE}"]},
                    "actions": {"Move_deal_to_chat_booked": hs("UpdateDeal", {"dealId": f"@{{{LATEST_DEAL}?['id']}}", "body": {"properties": {"dealstage": CHAT_BOOKED}}}, {})},
                    "else": {"actions": {"Create_deal": hs("CreateDeal", {"body": f"@setProperty(setProperty(json('{{}}'),'properties',{deal_props}),'associations',{deal_assoc})"}, {}, retry=False)}}},
                # HubSpot only moves a lifecycle stage forward, so a refusal here is fine.
                "Set_lifecycle": hs("UpdateContact", {"contactId": f"@{{{CID27}}}", "body": {"properties": {"lifecyclestage": "salesqualifiedlead"}}}, {"If_deal_to_move": ["Succeeded"]}),
                # Until the enquiry form and the first text flows (F1W, F14, F13, F2) move to HubSpot deals, the Lists pipeline row
                # for this email moves to Discovery booked too, so nobody who has booked gets a "you haven't booked yet" text.
                **column_map_actions({"Set_lifecycle": ["Succeeded", "Failed"]}),
                "Find_list_row": {"type": "Query", "runAfter": {"Get_pipeline_items": ["Succeeded"]}, "inputs": {"from": "@body('Get_pipeline_items')?['value']",
                    "where": f"@and(equals(toLower(coalesce(item()?[coalesce({M}?['Email'],'__none__')],'')),toLower(coalesce({C27}?['email'],'-'))),contains(createArray('New lead','Contacted','Nurture'),item()?[coalesce({M}?['Stage'],'__none__')]))"}},
                "If_list_row": {"type": "If", "runAfter": {"Find_list_row": ["Succeeded"]}, "expression": {"greater": ["@length(body('Find_list_row'))", 0]},
                    "actions": sp_update_safe("Listbooked", "last(body('Find_list_row'))?['ID']", [("Stage", "'Discovery booked'"), ("Discovery date", START27),
                        ("Next action date", f"formatDateTime(convertFromUtc({START27},'{TZ}'),'yyyy-MM-dd')")], {}),
                    "else": {"actions": {}}},
                "Tell_Mitch_in_Teams": teams(f"<p><b>Chat booked: @{{{WHO27}}}</b></p><p>@{{{WHEN27}}}<br>@{{{CONTACT_LINE}}}</p><p>@{{{ANSWERS_HTML}}}</p><p><a href=\"@{{{CONTACT_LINK}}}\">Open in HubSpot</a></p>",
                    {"If_deal_to_move": ["Succeeded"]}),
                "Text_Mitch_booking": text_mitch(f"concat('Chat booked: ',{WHO27},', ',formatDateTime(convertFromUtc({START27},'{TZ}'),'ddd d MMM h:mm tt'),'. Fix first: ',{_label('fix_first')},'.')",
                    {"If_deal_to_move": ["Succeeded"]}),
            },
            "else": {"actions": {}}},
    },
    "else": {"actions": {}}}
f27 = {
    "Find_recent_bookings": _search_bookings("Find_recent_bookings", "hs_createdate", f"addMinutes({RUN_AT},-60)", RUN_AT),
    "For_each_booking": {"type": "Foreach", "runAfter": {"Find_recent_bookings": ["Succeeded"]}, "foreach": "@coalesce(body('Find_recent_bookings')?['results'],json('[]'))",
        "runtimeConfiguration": {"concurrency": {"repetitions": 1}}, "actions": f27_book},
}
package("xero/F27_Mediawise_Chat_booked_HubSpot.zip", "F27 Mediawise Chat booked (HubSpot)", "Every 5 minutes: a chat booked on the HubSpot meetings page moves or makes the deal (Chat booked) and tells Mitch in Teams and by text with the booking answers",
        {"Every_5_minutes": {"type": "Recurrence", "recurrence": {"frequency": "Minute", "interval": 5}, "runtimeConfiguration": {"concurrency": {"runs": 1}}}},
        f27, [HS, SP, TM])

# ---- F28 ----
# Each run looks at chats starting 30 to 35 minutes after it, so each chat gets one reminder. A missed run only loses a reminder.
f28_book = _read_booking("For_each_chat")
f28_book["If_still_on"] = {"type": "If", "runAfter": {"Get_contact": ["Succeeded", "Failed"]},
    "expression": {"and": [HAS_CONTACT, {"not": {"equals": [f"@coalesce({B27}?['properties']?['hs_meeting_outcome'],'')", "CANCELED"]}}]},
    "actions": {
        "Remind_Mitch_in_Teams": teams(f"<p><b>Chat in 30 minutes: @{{{WHO27}}}</b></p><p>@{{{CONTACT_LINE}}}</p><p>@{{{ANSWERS_HTML}}}</p><p>@{{if(startsWith({JOIN27},'http'),concat('<a href=\"',{JOIN27},'\">Join the call</a> | '),'')}}<a href=\"@{{{CONTACT_LINK}}}\">Open in HubSpot</a></p>", {}),
        "Text_Mitch_call_soon": text_mitch(f"concat('Chat in 30 min: ',{WHO27},' ',coalesce({C27}?['mobilephone'],{C27}?['phone'],''),'. Fix first: ',{_label('fix_first')},'.')", {})},
    "else": {"actions": {}}}
f28 = {
    "Find_chats_starting_soon": _search_bookings("Find_chats_starting_soon", "hs_meeting_start_time", f"addMinutes({RUN_AT},30)", f"addMinutes({RUN_AT},35)"),
    "For_each_chat": {"type": "Foreach", "runAfter": {"Find_chats_starting_soon": ["Succeeded"]}, "foreach": "@coalesce(body('Find_chats_starting_soon')?['results'],json('[]'))",
        "runtimeConfiguration": {"concurrency": {"repetitions": 5}}, "actions": f28_book},
}
package("xero/F28_Mediawise_Chat_reminder_HubSpot.zip", "F28 Mediawise Chat reminder (HubSpot)", "Every 5 minutes: reminds Mitch in Teams and by text 30 minutes before a chat booked on the HubSpot meetings page, with the booking answers",
        {"Every_5_minutes": {"type": "Recurrence", "recurrence": {"frequency": "Minute", "interval": 5}}},
        f28, [HS, TM])
