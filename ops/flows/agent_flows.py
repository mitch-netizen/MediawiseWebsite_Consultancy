# =====================================================================================================
# WEBSITE CHAT AGENT TOOLS (2 Jan 2027): F29, F30, F31 are agent flows for the Copilot Studio customer conversation agent
# "Mediawise Solutions Assistant". Trigger "When an agent calls the flow" (Request, kind Skills); they answer with
# "Respond to the agent" (Response, kind Skills).
#   F29 Chat free times      reads free times on the 20 Min Discovery meeting link and returns them in Brisbane time
#   F30 Chat book discovery  books the 20 minute chat in HubSpot (scheduler API) and logs what they want to fix on the contact.
#                            HubSpot sends the Teams invite and reminders; F27 makes or moves the deal and tells Mitch.
#   F31 Chat send to Mitch   a question the agent can't answer, or a client's change request: HubSpot ticket on the contact,
#                            plus a Teams card and a text to Mitch
# HubSpot calls go through the custom connector "HubSpot Mediawise" (service key needs scheduler.meetings.meeting-link.read
# and crm.objects.tickets.write). The agent never reads CRM records: no search result goes back to the chat.
# Run by build.py with --xero, before solution.py.
# =====================================================================================================
SLUG = "mws/20-min-discovery-chat"   # chat-only copy of 20 Min Discovery (no CAPTCHA; the public page keeps one). Same calendar and hours.
MITCH_USER_ID = "108833529"   # HubSpot user id of the meeting link owner (not a secret)

def skills_trigger(fields, required):
    props = {k: {"title": t, "type": "string", "description": d, "x-ms-dynamically-added": True, "x-ms-content-hint": "TEXT"} for k, t, d in fields}
    return {"manual": {"type": "Request", "kind": "Skills", "inputs": {"schema": {"type": "object", "properties": props, "required": required}}}}

def respond(body, after):
    schema = {"type": "object", "properties": {k: {"title": k, "type": "string", "x-ms-dynamically-added": True} for k in body}}
    return {"type": "Response", "kind": "Skills", "runAfter": after, "inputs": {"statusCode": 200, "body": body, "schema": schema}}

def IN(k):
    return f"trim(coalesce(triggerBody()?['{k}'],''))"

def _from_ms(x):
    return f"addSeconds('1970-01-01T00:00:00Z',div({x},1000))"
SLOT = _from_ms("item()?['startMillisUtc']")

# ---- F29 Chat free times ----
def _av(a): return f"coalesce(body('{a}')?['linkAvailability']?['linkAvailabilityByDuration']?['1200000']?['availabilities'],json('[]'))"
AV = f"union({_av('Get_availability')},{_av('Get_availability_next_month')})"
NOW_MS = "div(sub(ticks(utcNow()),621355968000000000),10000)"
f29 = {
    "Get_availability": hs("GetMeetingAvailability", {"slug": SLUG, "timezone": "Australia/Brisbane"}, {}),
    "Get_availability_next_month": hs("GetMeetingAvailability", {"slug": SLUG, "timezone": "Australia/Brisbane", "monthOffset": 1}, {"Get_availability": ["Succeeded"]}),
    "Filter_slots": {"type": "Query", "runAfter": {"Get_availability_next_month": ["Succeeded", "Failed", "TimedOut"]}, "inputs": {"from": f"@{AV}",
        "where": f"@and(greater(item()?['startMillisUtc'],add({NOW_MS},7200000)),greaterOrEquals(formatDateTime(convertFromUtc({SLOT},'{TZ}'),'yyyy-MM-dd'),{IN('text')}))"}},
    "Times_text": {"type": "Select", "runAfter": {"Filter_slots": ["Succeeded"]}, "inputs": {"from": "@take(body('Filter_slots'),40)",
        "select": f"@concat(formatDateTime(convertFromUtc({SLOT},'{TZ}'),'dddd d MMMM h:mm tt'),' Brisbane time, start_time_utc ',formatDateTime({SLOT},'yyyy-MM-ddTHH:mm:ssZ'))"}},
    "Respond_times": respond({"free_times": "@{if(empty(body('Times_text')),'No free times found. Offer the booking page instead.',join(body('Times_text'),decodeUriComponent('%0A')))}"}, {"Times_text": ["Succeeded"]}),
    "Respond_failed": respond({"free_times": "Could not read free times just now. Offer the booking page instead: https://meetings-ap1.hubspot.com/mws/20-min-discovery"},
                              {"Get_availability": ["Failed", "TimedOut"]}),
}
package("F29_Mediawise_Chat_free_times.zip", "F29 Mediawise Chat free times", "Website chat agent tool: free times for the 20 minute chat, in Brisbane time",
        skills_trigger([("text", "From date", "Optional. Earliest date the visitor wants, as yyyy-MM-dd. Leave empty for the next available times.")], []), f29, [HS])

# ---- F30 Chat book discovery ----
FIX_CODES = ["never_miss_an_enquiry", "quotes_same_day", "get_paid_faster", "onboarding_on_autopilot", "monday_morning_numbers"]
TEAM_CODES = ["just_me", "2_to_5", "6_to_15", "16_or_more"]
ACC_CODES = ["xero", "myob", "quickbooks", "other", "none"]
def _code(k, codes, default):
    # the agent may pass "6 to 15" or "Xero", so match on lower case with spaces as underscores
    norm = f"replace(toLower({IN(k)}),' ','_')"
    return f"if(contains(createArray({','.join(repr(c) for c in codes)}),{norm}),{norm},'{default}')"
START30 = f"div(sub(ticks({IN('text_5')}),621355968000000000),10000)"   # Unix ms, as the scheduler API requires
def _nv(name, val):
    return f"setProperty(setProperty(json('{{}}'),'name','{name}'),'value',{val})"
FORM30 = "@createArray(" + ",".join([_nv("company", IN('text_4')), _nv("mobilephone", IN('text_3')), _nv("fix_first", _code('text_7', FIX_CODES, 'not_sure_yet')),
                                     _nv("team_size", _code('text_8', TEAM_CODES, 'just_me')), _nv("accounting_software", _code('text_9', ACC_CODES, 'other'))]) + ")"
f30 = {
    "Book": hs("BookMeeting", {"timezone": "Australia/Brisbane", "body": {
        "slug": SLUG, "firstName": f"@{{{IN('text')}}}", "lastName": f"@{{{IN('text_1')}}}", "email": f"@{{toLower({IN('text_2')})}}",
        "startTime": f"@{START30}", "duration": 1200000, "timezone": "Australia/Brisbane", "locale": "en-au",
        "likelyAvailableUserIds": [MITCH_USER_ID], "formFields": FORM30}}, {}, retry=False),
    "Log_what_they_want": log_hubspot(f"toLower({IN('text_2')})", IN('text_3'), f"concat({IN('text')},' ',{IN('text_1')})", IN('text_4'), "'note'",
        "'Booked from the website chat'", f"concat('Booked a 20 minute chat from the website chat. What they want to fix: ',{IN('text_6')})", "''", {"Book": ["Succeeded"]}),
    "Respond_booked": respond({"result": f"@{{concat('Booked for ',formatDateTime(convertFromUtc({IN('text_5')},'{TZ}'),'dddd d MMMM h:mm tt'),' Brisbane time. HubSpot is emailing the invite to ',toLower({IN('text_2')}),'.')}}"}, {"Book": ["Succeeded"]}),
    "Respond_failed": respond({"result": "@{concat('Booking failed, so nothing was booked. Offer the booking page: https://meetings-ap1.hubspot.com/mws/20-min-discovery . Error: ',substring(string(coalesce(body('Book'),'')),0,min(300,length(string(coalesce(body('Book'),''))))))}"}, {"Book": ["Failed", "TimedOut"]}),
}
package("F30_Mediawise_Chat_book_discovery.zip", "F30 Mediawise Chat book discovery", "Website chat agent tool: books the 20 minute chat with Mitch in HubSpot",
        skills_trigger([
            ("text", "First name", "Visitor's first name"), ("text_1", "Last name", "Visitor's last name"), ("text_2", "Email", "Visitor's email address"),
            ("text_3", "Mobile", "Visitor's mobile number"), ("text_4", "Business name", "Visitor's business name"),
            ("text_5", "Start time UTC", "The start_time_utc of the chosen time, exactly as the free times tool gave it"),
            ("text_6", "What to fix", "In a sentence, what they most want help with"),
            ("text_7", "Build code", "Optional. One of never_miss_an_enquiry, quotes_same_day, get_paid_faster, onboarding_on_autopilot, monday_morning_numbers if they named one, else leave empty"),
            ("text_8", "Team size", "Optional. One of just_me, 2_to_5, 6_to_15, 16_or_more"),
            ("text_9", "Accounting software", "Optional. One of xero, myob, quickbooks, other, none"),
        ], ["text", "text_1", "text_2", "text_3", "text_4", "text_5", "text_6"]), f30, [HS])

# ---- F31 Chat send to Mitch ----
EM31 = f"toLower({IN('text_1')})"
NAME31 = IN('text')
CID31 = "variables('ContactId')"
TICKET_TEXT = f"concat({IN('text_4')},decodeUriComponent('%0A%0A'),'From: ',{NAME31},', ',{EM31},if(empty({IN('text_2')}),'',concat(', ',{IN('text_2')})),if(empty({IN('text_3')}),'',concat(', ',{IN('text_3')})),decodeUriComponent('%0A'),'Sent from the website chat.')"
SUBJ31 = f"concat(if(equals(toLower({IN('text_5')}),'change request'),'Change request','Question'),': ',if(empty({IN('text_6')}),{NAME31},{IN('text_6')}))"
first_name = f"first(split({NAME31},' '))"
last_name = f"trim(substring({NAME31},length(first(split({NAME31},' ')))))"
f31 = {
    "Init_contact": {"type": "InitializeVariable", "runAfter": {}, "inputs": {"variables": [{"name": "ContactId", "type": "string", "value": ""}]}},
    "Find_contact": hs("SearchContacts", {"body": {"filterGroups": [{"filters": [{"propertyName": "email", "operator": "EQ", "value": f"@{{{EM31}}}"}]}], "properties": ["email"], "limit": 1}}, {"Init_contact": ["Succeeded"]}),
    "If_found": {"type": "If", "runAfter": {"Find_contact": ["Succeeded"]}, "expression": {"greater": ["@length(coalesce(body('Find_contact')?['results'],json('[]')))", 0]},
        "actions": {"Set_found": {"type": "SetVariable", "runAfter": {}, "inputs": {"name": "ContactId", "value": "@{first(body('Find_contact')?['results'])?['id']}"}}},
        "else": {"actions": {
            "Create_contact": hs("CreateContact", {"body": {"properties": {"email": f"@{{{EM31}}}", "firstname": f"@{{{first_name}}}", "lastname": f"@{{{last_name}}}",
                "mobilephone": f"@{{{IN('text_3')}}}", "company": f"@{{{IN('text_2')}}}"}}}, {}, retry=False),
            "Set_new": {"type": "SetVariable", "runAfter": {"Create_contact": ["Succeeded"]}, "inputs": {"name": "ContactId", "value": "@{body('Create_contact')?['id']}"}}}}},
    "Create_ticket": hs("CreateTicket", {"body": "@" + f"setProperty(setProperty(json('{{}}'),'properties',setProperty(setProperty(setProperty(setProperty(json('{{}}'),'hs_pipeline','0'),'hs_pipeline_stage','1'),'subject',{SUBJ31}),'content',{TICKET_TEXT})),'associations',if(empty({CID31}),json('[]'),createArray(setProperty(setProperty(json('{{}}'),'to',setProperty(json('{{}}'),'id',{CID31})),'types',createArray(setProperty(setProperty(json('{{}}'),'associationCategory','HUBSPOT_DEFINED'),'associationTypeId',16))))))"},
        {"If_found": ["Succeeded", "Failed"]}, retry=False),
    "Tell_Mitch_in_Teams": teams(f"<p><b>Website chat: @{{{SUBJ31}}}</b></p><p>@{{{_html(TICKET_TEXT)}}}</p><p><a href=\"https://app-ap1.hubspot.com/contacts/444059314/record/0-5/@{{body('Create_ticket')?['id']}}\">Open the ticket in HubSpot</a></p>",
        {"Create_ticket": ["Succeeded", "Failed"]}),
    "Text_Mitch": text_mitch(f"concat('Website chat, ',{SUBJ31},'. From ',{NAME31},'. Details in Teams and HubSpot.')", {"Create_ticket": ["Succeeded", "Failed"]}),
    "If_reached_Mitch": {"type": "If", "runAfter": {"Tell_Mitch_in_Teams": ["Succeeded", "Failed"], "Text_Mitch": ["Succeeded", "Failed"]},
        "expression": {"or": [{"equals": ["@actions('Create_ticket')?['status']", "Succeeded"]}, {"equals": ["@actions('Tell_Mitch_in_Teams')?['status']", "Succeeded"]},
                              {"equals": ["@actions('Text_Mitch')?['status']", "Succeeded"]}]},
        "actions": {"Respond_sent": respond({"result": "Sent to Mitch. He replies within one business day."}, {})},
        "else": {"actions": {"Respond_failed": respond({"result": "Sending failed, so Mitch has not received this. Ask them to email mitch@mediawisesolutions.au or book a chat at https://meetings-ap1.hubspot.com/mws/20-min-discovery"}, {})}}},
}
package("F31_Mediawise_Chat_send_to_Mitch.zip", "F31 Mediawise Chat send to Mitch", "Website chat agent tool: passes a question or a client's change request to Mitch (HubSpot ticket, Teams, text)",
        skills_trigger([
            ("text", "Name", "Visitor's full name"), ("text_1", "Email", "Visitor's email address"), ("text_2", "Business name", "Optional. Their business"),
            ("text_3", "Mobile", "Optional. Their mobile"), ("text_4", "Message", "The question or the change they want, in their words"),
            ("text_5", "Kind", "question or change request"), ("text_6", "About", "Optional. The service or build it's about"),
        ], ["text", "text_1", "text_4", "text_5"]), f31, [HS, TM])

# =====================================================================================================
# WEBSITE CHAT, AZURE ROUTE (2 Jan 2027): F29W, F30W, F31W are copies of F29, F30 and F31 that the website's own chat
# (functions/api/chat.ts, a Claude model in Microsoft Foundry) calls over HTTP. Same steps; only the trigger and the reply
# differ. The HTTP trigger is set to Anyone, so its URL (which carries its own signature) is the secret. It lives only in
# the Cloudflare Pages variables CHAT_FREE_TIMES_URL, CHAT_BOOK_URL and CHAT_SEND_URL, never in the repo or the browser.
# The Copilot Studio copies (F29 to F31) keep working unchanged.
# =====================================================================================================
import copy as _copy

def _web_actions(actions):
    acts = _copy.deepcopy(actions)
    def walk(x):
        if isinstance(x, dict):
            if x.get("type") == "Response" and x.get("kind") == "Skills":
                x["kind"] = "Http"
                body = x["inputs"]["body"]
                x["inputs"] = {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": body}
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(acts)
    return acts

WEB_TRIGGER = {"manual": {"type": "Request", "kind": "Http", "inputs": {"method": "POST", "triggerAuthenticationType": "All"}}}
package("F29W_Mediawise_Web_chat_free_times.zip", "F29W Mediawise Web chat free times", "Website chat (Azure route): free times for the 20 minute chat, in Brisbane time. Called by the site's /api/chat.",
        WEB_TRIGGER, _web_actions(f29), [HS])
package("F30W_Mediawise_Web_chat_book_discovery.zip", "F30W Mediawise Web chat book discovery", "Website chat (Azure route): books the 20 minute chat in HubSpot. Called by the site's /api/chat.",
        WEB_TRIGGER, _web_actions(f30), [HS])
package("F31W_Mediawise_Web_chat_send_to_Mitch.zip", "F31W Mediawise Web chat send to Mitch", "Website chat (Azure route): a question or change request to Mitch (HubSpot ticket, Teams, text). Called by the site's /api/chat.",
        WEB_TRIGGER, _web_actions(f31), [HS, TM])
