# Mediawise Solutions: handover for Claude Code

Owner: Mitch Harris, sole trader, ABN 27 565 980 600. Business email mitch@mediawisesolutions.au (mitch.harris@outlook.com.au bounces, don't use it).
Mitch is on a Mac. He prefers Australian English, no corporate jargon, and no dashes in emails or messages written for him. Never enter passwords; he signs in himself.

Canva rule (Mitch, 29 Nov): whenever you build a design in Canva, build everything as individual editable elements. All text is real text boxes, all shapes are real shapes, logos and photo slots are separate image elements. Never place a flattened image of a finished design, or of text or shapes, onto the page.

Last updated 7 Dec 2026.

## 1. Website (this repo)

- Next.js 16 static export (`output: "export"`, `trailingSlash`). Build with `npm run build`.
- Hosted on Cloudflare Pages, domain mediawisesolutions.au (DNS on Cloudflare).
- Branches:
  - `website-rebuild` is PRODUCTION and the GitHub default branch (28 Nov). Pushing to it deploys the live site. Confirmed in Cloudflare Pages (project mediawisewebsite-consultancy, account Mitch@mediawisesolutions.com.au): production branch website-rebuild, domains mediawisesolutions.au and www.
  - `archive/main-2026-05` is the old `main`, renamed 28 Nov (nothing in it that isn't in website-rebuild). Vercel's Git link was removed 28 Nov.
  - `redesign` is the working branch (preview at redesign.mediawisewebsite-consultancy.pages.dev).
  - Workflow: commit on `redesign`, build, then fast forward and push `website-rebuild`. A change merged into `redesign` is NOT live until `website-rebuild` is pushed. That's what happened with the Stripe links: they sat on `redesign` until 25 Nov.
- Content lives in `app/lib/content.ts`: areas, offers, bundles, faqs and Stripe deposit links.
- SEO: `app/lib/seo.ts` (pageMeta), JSON-LD in layout and pages, `app/robots.txt/route.ts` allows AI crawlers and sets Content-Signal (search, ai-input, ai-train all yes), `llms.txt` and `llms-full.txt` routes, and `app/sitemap.ts`.
- Positioning: only the five automation builds are fixed scope and fixed price. Everything else (marketing, sales, diagnostics, part time leadership) is bespoke. Keep wording consistent with that.

### Enquiry form (live 3 Dec, replaces Jotform for leads)

- On-site form (`app/components/EnquiryForm.tsx`, questions in `app/lib/enquiry.ts`) posts to the Pages Function `functions/api/enquiry.ts`, which checks Cloudflare Turnstile (widget "Mediawise enquiry form", site key ends rXMRpsWU6) and forwards to flow F1W "Mediawise Website enquiry" (id 78b0aa64-90d4-47fd-b8ee-ba55d8f00629, built by `ops/flows/build.py`).
- Secrets `TURNSTILE_SECRET` and `ENQUIRY_FLOW_URL` live only in Cloudflare Pages variables (Production and Preview are separate). Changes apply on the next deployment. Failed checks return Cloudflare's reason codes in `detail`.
- F1W creates the Pipeline row (stage Contacted, tracking and extra answers in new columns) and posts a Teams card via the Flow bot. 3 Dec: card step succeeds but Mitch did not see it; check the Flow bot chat or move it to a channel.
- Old F1 (Jotform lead) switched OFF 3 Dec. F6 onboarding still uses Jotform.
- 3 Dec cleanup done: test rows 9 to 11, test Forms flow, Microsoft Forms test form and duplicate Turnstile widget removed.

### Booking gate, native onboarding, Jotform gone (3 Dec)

- All Jotforms were deleted 3 Dec. Nothing may depend on Jotform now. Old F1 and old F6 (id 0fd31e02) are OFF.
- `/contact/#book` (`BOOK_PATH` in `app/lib/content.ts`) is the booking gate (`app/components/BookingGate.tsx`, 1 Jan 2027): booking first. The HubSpot calendar shows straight away, full width, through HubSpot's own embed script (`app/components/BookingCalendar.tsx`, auto height, a booking fires `generate_lead` with method booking). Its form asks the pre-call questions, so nobody types details twice. "Send a message instead" opens the enquiry form (first and last name asked separately, sent to the API joined as `name`), whose thank you screen offers the calendar prefilled. Offer pages and `/get-paid-faster-chat/` use the same gate at `#details`. Site booking buttons point at `BOOK_PATH`.
- F3 has a fallback: a "20 minute chat" booking with no matching pipeline row creates one (source `booking_link`, stage Discovery booked) and posts a Teams alert. Imported and on 3 Dec but NOT yet proven on a real event (the calendar trigger lagged more than 15 minutes on the test, which was cancelled). Check the first real booking.
- F2 (new booking link) imported and on 3 Dec.
- Onboarding: `/onboarding/` (noindex) posts to `functions/api/onboarding.ts`, which checks Turnstile and forwards to flow F6W "F6W Mediawise Onboarding website" (id 6c13b3f1-59b0-418e-b5d8-8066252b1407, ON). It needs the Cloudflare Pages variable `ONBOARDING_FLOW_URL` (the F6W trigger URL, Production and Preview, then redeploy). Until it is set the form returns not_configured. Live on production 3 Dec (`88ac547`). `ONBOARDING_FLOW_URL` is set (both environments) and the form works.

### Approvals, autonomy design, sender (3 Dec night)

- Goal: the whole lead to client process runs without Mitch touching lists or stages. For now Mitch approves every client-facing message. Agents prepare each step and write the draft to the **Mediawise Approvals** list (team site, id 3c93c387-4b6f-4fff-a951-21703a54898f). Mitch sets Status to Approved, Edited or Rejected. Nothing reaches a client otherwise.
- **F11 "Send approved drafts"** (id e4194434-3c61-4519-aeef-e9e8aba88477, ON, polls every minute): on Approved or Edited it sends the email (Channel Email; SMS raises a Teams alert until a connector exists), sets Status Sent, and logs a row in **Mediawise Feedback**. Rejected logs feedback and sets Declined. Proven 3 Dec with item 1 ("TEST approval flow check", to mitch@mediawisesolutions.au): email arrived, Status Sent, feedback row "Approved unchanged". Gotcha: edits made before the trigger's first poll after enabling are not seen, so edit again.
- Agents "learn" from the Feedback list plus a playbook they read each run. That is not model retraining.
- `SENDER` in `ops/flows/build.py` is notifications@mediawisesolutions.au again (see Deleted users incident); flows only use it after re-import.
- 3 Dec re-imported with Update and switched back ON with the blank sender: F1W, F2, F3, F6W, F7 (with the Yes fix), F9, F10, F11. Deliberately NOT re-imported: F1 and F6 (old Jotform flows, off, retired). Still to import: F4 and F8 (zips in `ops/flows/dist/xero/`); they stay OFF until F4 is retested against the TEST Xero Check row and Mitch OKs the F8 live test. F7's import also needs the Xero Magnetism connection picked.
- Still to build: agents per step (outreach, discovery prep, proposal, onboarding, go live, results) writing to Approvals; schedule the three agents; Approve buttons and a "Needs approval" view; Approvals on the Mediawise Ops page; F5 Won; discovery call notes (Teams transcript or Copilot recap pulled by a flow into the client record for the proposal agent, plus a recording consent line in the booking confirmation).
- Test data awaiting Mitch's OK to delete: Approvals item 1 and its Feedback row, pipeline rows 7 and 8, folder `Clients/TEST Onboarding Web`.

### Deleted users incident (3 Dec)

- 3 Dec 7:39am the users MediawiseSolutions1@ and notifications@ were deleted by mistake (thought to be extra licences). Effects: the shared Bookings page showed "Some error occurred" (site and outreach emails link to it) and shared mailbox sends failed.
- Restored from Deleted users the same night. Both are **unlicensed and cost nothing**. Do NOT delete them: MediawiseSolutions1@ owns the booking page, notifications@ is a shared mailbox (Mitch has Send As and Full Access).
- 4 Dec: re-imported with Update and switched back ON with the shared mailbox sender: F11, F2, F3, F6W. F9 and F10 NOT yet re-imported (F10 only emails Mitch; F9 still emails clients directly with an attachment, so it should move to Approvals first). F4 and F8 not imported.
- 4 Dec: F2 (day 1, 3, 7 nudges), F3 (prep email), F6W (access request), and in the unimported Xero zips F4 (proposal follow ups) and F8 (go live how-to) now write a Pending row to Mediawise Approvals instead of emailing. Still emailing clients directly: F9 results report, and the Xero invoice that F8 emails from Xero. F4's alert text still mentions Jotform Sign: decide how agreements are signed (Xero online quote acceptance is the simplest).
- 4 Dec: Power Automate flagged the Xero Magnetism connection as needing reauthentication (affects F7 live, and F4, F8). Mitch must reauthenticate it.
- Booking page works again. `SENDER` in `ops/flows/build.py` is set back to notifications@mediawisesolutions.au (Reply To Mitch). Zips rebuilt but NOT yet imported: until each flow is re-imported with Update (and switched back ON), it still sends from Mitch's mailbox. Send As can take up to an hour to apply.

### Xero without Magnetism (4 Dec)

- Magnetism is too expensive. Replacement: custom connector "Xero Mediawise" from `ops/xero/xero.swagger.json` (OAuth 2.0, scopes offline_access, accounting.contacts, accounting.invoices; quotes sit under invoices). Xero's Free single organisation plan is $0 (1,000 calls a day, 5 GB), see developer.xero.com/single-org-app-pricing. Mitch creates the Xero app and types client id and secret himself.
- `ops/flows/xero_flows.py` calls the connector (operations GetContacts, CreateContacts, CreateQuotes, GetInvoices, CreateInvoices; EmailInvoice exists in the swagger but no flow uses it). `XR` in build.py is `shared_xero-20mediawise-5f853cc39e3f7bc368-5f2ca0ac79a8f62c9c` (checked against the real connector 4 Dec).
- **Import route (4 Dec):** the legacy package importer (make.powerapps.com/flows/import) can NOT import flows that use a custom connector: it fails with "The operation '<guid>' for object ID '680016bf-...' was not found". Use the solution package instead: `python3 build.py --xero` also builds `ops/flows/dist/xero/Mediawise_Xero_flows_solution.zip` (via `solution.py`), imported at Solutions, Import solution. The importing user needs a Dataverse role with prvImportCustomization (System Customizer or System Administrator); Mitch's normal account was missing it until the Global Admin account added the role on 4 Dec. When importing, pick the existing SharePoint, Teams and Outlook connections plus "Xero Mediawise". Import leaves the flows OFF. `validate.py` skips the solution zip.
- **Status 4 Dec:** solution imported. New F4 (730c4617-a1d9-40e1-904f-fdff1423ee6b) is ON and proven: made quote QU-0001 from the TEST row, set Agreement status Sent. New F7 (883a4899-09b9-4e9b-a959-bb65be78a871) is ON; the old Magnetism F7 (265c0cb1) and old F4 (0de1d48b) and F8 (f7f08b96) are OFF and can be deleted once Mitch is happy. New F8 (2089248d-01e7-4a6f-b328-b58330bbd633) is OFF.
- F4 did not write the Xero contact ID back to the pipeline row (field_15 stayed blank). Check whether F8 needs it before F8 goes live.
- **F8 changed 4 Dec:** the final invoice is now created as a DRAFT and Xero emails nothing. The go live email goes to Approvals; the Teams alert tells Mitch to check, approve and send the draft invoice in Xero. This rebuilt F8 zip/solution has NOT been imported yet (the F8 now in Power Automate is the earlier build that still creates an AUTHORISED invoice and emails it), so re-import the solution before ever switching F8 on. F8 live test still needs Mitch's OK.
- 4 Dec test cleanup done with Mitch's OK: Xero quote QU-0001 deleted, Xero contact "TEST Xero Check" archived (Xero cannot delete contacts with activity), pipeline row 4 moved to the OneDrive site recycle bin. An older Xero contact "Test Client" (mitch.harris@outlook.com.au) was left alone.

### Single solution, SMS, quote acceptance (4 Dec, later)

- **Legacy package import is now disabled** by the admin ("Create in Dataverse solutions"). Everything goes in via Solutions, Import solution. `python3 build.py --xero` builds `ops/flows/dist/xero/Mediawise_Xero_flows_solution.zip` with F2, F3, F4, F7, F8, F9, F10, F11, F13, F14. Not in it on purpose: F1W, F6W, F12 (HTTP trigger URLs are saved in Cloudflare and on the Mac, a re-created flow gets a new URL) and retired F1, F6. Flow ids in the solution are fixed from 4 Dec (uuid5 of the flow name), so re-importing now UPDATES. The first imports that day (random ids) left duplicates; the old copies are OFF, not deleted. `SOL_ONLY=F13_ python3 build.py --xero` builds a one flow solution.
- **Magnetism flows and connection deleted.** Quotes: F4 creates a DRAFT quote with the agreement terms, Mitch attaches the filled Automation Services Agreement PDF and sends it from Xero; F4 polls `GET /Quotes?Status=ACCEPTED` (quote Reference = pipeline Title) and sets Agreement status Signed. The Xero Mediawise connector needed `GetQuotes` added: done 4 Dec in the connector's swagger editor (type a JSON line under `/Quotes:`).
- **SMS is live.** Custom connector "Mobile Message SMS" (made in the swagger editor, basic auth; id `shared_mobile-20message-20sms-5f853cc39e3f7bc368-5f2ca0ac79a8f62c9c`, `MM` in build.py). Mobile Message requires `sender`: set to 61420166136 (`MM_SENDER`). SMS goes through Approvals (Channel SMS, ToAddress mobile): **F13** sends approved SMS, **F14** drafts the first text (booking link) when a Contacted pipeline row with a mobile appears (it replaces the SMS step in F1W, which is untouched). F11 ignores SMS rows. Proven 4 Dec: F14 drafted, Mitch approved, text arrived.
- **F9 results email now goes to Approvals** (report file is sent by hand from the client folder).
- **Agents scheduled (4 Dec, on Mitch's Mac, weekdays, drafts only):** outreach (about 9:15am, `ops/agents/outreach.md`) and proposal (about 9:53am, `ops/agents/proposal.md`, drafts the proposal email for rows at Discovery booked whose chat has passed). Marketing/BDM agent still to do. Runs need the Claude app open and the Mac awake.
- **Approvals on the Ops page:** "Waiting for your approval" (view "Pending approval") sits at the top of the "Due and to approve" column. 7 Dec: removed a duplicate copy at the bottom (mislabelled "Open tasks") and an unfiltered Jobs list, restored the "Jobs due in 3 days" heading. Page edit trick: modern page CanvasContent1 is HTML here; checkoutpage, MERGE the Site Pages item, then sitepages publish. Zone index/position must be unique.
- Approvals list direct link: https://mediawisesolutions667.sharepoint.com/sites/MediawiseSolutions/Lists/Mediawise%20Approvals/AllItems.aspx (not yet on the Ops page, to do). Setting Status before a flow's first poll after enabling is missed: set Pending then Approved again.
- Never set Approvals Status to Approved myself: Mitch approves everything (the auto classifier blocks it too).
- Chrome tool tips: Power Apps custom connector editor is at make.powerapps.com/.../customconnectors (Edit may need a second click and ~10 seconds); its swagger editor accepts typed JSON; toggle enabled switches in the flows list with `input[role=switch].click()` on elements captured before clicking.

### Own accept page, F15 gateway (5 to 7 Dec)

- **Replaces Xero online quote acceptance.** F4 makes the Xero quote as a DRAFT, writes a random `Accept token` on the pipeline row and drafts the proposal email (link `/agreement/?t=<token>`) to Approvals. The client sees the quote for the first time on that page. Nothing is ever sent from Xero.
- Page `/agreement/` (`app/components/AgreementClient.tsx`, noindex) posts to the Pages Function `functions/api/agreement.ts`, which forwards to flow **F15 "Agreement gateway"** (id 5507f8de-8ea9-3643-0275-f155990e5f6c, HTTP trigger set to Anyone, URL is a secret in Cloudflare var `AGREEMENT_FLOW_URL`). Other Cloudflare vars: `AGREEMENT_CODE_SECRET`, `TURNSTILE_SECRET`. Production and Preview are separate.
- Steps: open (masked mobile only) then "Text me a code" (Turnstile) then the 6 digit view code opens the proposal, then a second, different accept code plus tick box and typed name. The Function makes and checks the codes (HMAC, nothing stored, valid 5 to 10 minutes). F15 only texts the code it is given. **Instant SMS for these 2FA codes is the one approved exception to "nothing reaches a client without Approvals".**
- 5 wrong codes lock the link, 5 sends max. New pipeline text columns: `Accept token`, `Accept attempts`, `Accept sends` (internal names `Accept_x0020_token` and so on).
- On accept F15: sets Agreement status Signed, Stage Won, appends an audit line to Notes (time, typed name, verified mobile ending, IP, device), moves the Xero quote Draft to Sent to Accepted (Xero refuses Draft straight to Accepted; two POSTs to /Quotes that repeat contact, date and lines), drafts the deposit email (Stripe link by offer, `OFFER_PAY` in `xero_flows.py`) to Approvals, and posts a Teams alert. The quote is found by id from the `[Xero quote id ...]` marker in Notes.
- Test codes without a phone: the Function passes the code to F15 in the `sendcode` trigger body, so it is readable in the F15 run history (trigger outputs, field `code`). Only for Mitch's own test rows.
- Designer notes: edit the live flow in the browser rather than sending zips for small fixes (Mitch's preference). The + on the horizontal split line makes a PARALLEL branch, use the + on the vertical connector. A SharePoint HttpRequest body is plain text, so expressions must be `@{...}` and numbers unquoted. Left toolbar magnifier is "Go to operation".
- Repo mirror: `xero_flows.py` matches the live flow as of commit 13c8c26. The old unused "Quote accept body" step still exists live (harmless). "Quote failed alert" only fires if "Mark quote accepted" fails.
- Preview works (redesign.mediawisewebsite-consultancy.pages.dev). **Production is not set up for it yet**: needs the Cloudflare vars on Production, the Turnstile widget to allow mediawisesolutions.au, and a push of `website-rebuild` (Mitch's OK).
- Test data from this (awaiting Mitch's OK to delete): pipeline rows 13 to 16, Approvals items 15 and 16 (and earlier ones) plus Feedback rows, Jobs rows, Xero quotes QU-0002, QU-0003, QU-0004, matching Xero contacts, client folders, and old duplicate flow copies (OFF). Row 16 "TEST Accept Page" is the current test row (reset by setting Stage Proposal sent, Agreement status Sent, Accept attempts 0, Accept sends 0).
- F8 was switched ON by mistake once: it must be OFF until Mitch OKs the live test.

### Stripe deposits, call notes, flow cleanup (7 Dec)

- **F16 "Stripe deposits"** (id 6890283e-f157-52bd-b02f-838ced10b260, ON, every 15 min): reads paid Stripe Checkout sessions from the last 3 days, matches the payer email to a pipeline row, ticks Deposit paid, sets Stage Build, updates the Jobs row and posts a Teams alert. Any one off paid checkout from a matching email counts as a deposit; care plan subscriptions are ignored. First run succeeded; not yet proven on a real deposit.
- Stripe uses the custom connector **"Stripe Payments"** (`ops/stripe/stripe.swagger.json`, read only, API key typed by Mitch). The older broken "Stripe Mediawise" connector and its connection were deleted 7 Dec. Changing a custom connector's auth type after creation breaks it: make a new one.
- **F17 "Call notes prompt"** (ON, every 30 min): one Teams reminder to add call notes to the pipeline row after a discovery call.
- 26 old OFF flows deleted. Setting Stage to Live is still done by hand. F8 stays OFF.

### Agents (started 3 Dec night)

- **F12 "Agent gateway"** (id e4fbc9ae-9b8e-4335-8d51-70b6b7a29e24, ON). HTTP trigger. `{"action":"read"}` returns pipeline, recent Feedback and Approvals; `{"action":"draft",...}` creates one Pending Approvals row. It cannot send. Its trigger URL is a secret: kept in `~/.config/mediawise/f12.url` (chmod 600) on Mitch's Mac, never in the repo or chat.
- `ops/agents/`: `gateway.py` (read/draft helper), `playbook.md` (voice, offers, rules; every agent reads it each run), `outreach.md` (run instructions for the first agent: Outreach drafts for new website enquiries). Edit the playbook when Mitch gives a standing rule.
- Known conflict: F2 (day 1 nudge) and F3 (prep email on booking) still email clients directly, which breaks "nothing reaches a client without approval". Decide whether to switch them to write to Approvals instead.
- Next: save the F12 URL, run the outreach agent once by hand against a TEST lead, then schedule it.

### Cleanup (7 Dec)

- With Mitch's OK, all rows in Pipeline, Approvals, Feedback and Jobs and the two TEST client folders went to the recycle bin. Earlier notes about test rows are out of date.
- Xero test quotes QU-0002, QU-0003, QU-0005 deleted 8 Dec with Mitch's OK.
- F5 Won is overtaken by F4, F15, F16 and F6W. F16 now drafts the onboarding form email to Approvals on a first deposit (re-imported and ON 7 Dec, not yet proven on a real deposit).
- Referral terms decided 7 Dec (pay after final payment, 90 days, no care plan fee); still to be checked by an accountant or lawyer.
- 8 Dec: the "Basket supplier" listing was a spare and is removed. The real profile (personal Google account) is correct on category, phone, website, hours and areas. Also 8 Dec: new description, 8 added services and Public relations firm category removed (Google review pending).

### Search Console and old domain (8 Dec)

- Google Search Console: domain property mediawisesolutions.au on Mitch's PERSONAL Google account (harrismitch66), verified by a TXT record in Cloudflare (do not remove it). Sitemap submitted, 18 pages found. Mitch chose to keep the business profile and Search Console on the personal account for now.
- mediawisesolutions.com.au does not resolve (no web or email) and Mitch says it can't be fixed. The Cloudflare login and a Google Workspace account still use that address: move the logins to the .au email, one at a time, with Mitch typing passwords.

### Short booking form and pre-call questionnaire (26 to 28 Dec)

- The enquiry form (`app/components/EnquiryForm.tsx`, `QUESTIONS` in `app/lib/enquiry.ts`) is short: contact details, industry, what to fix first. Its thank you screen opens the calendar and says a questionnaire must be done before the call, with Do it now (opens it on the page) or Email it to me.
- Questionnaire page `/prepare/` (noindex, `PREP_QUESTIONS`, five sections each with a Not applicable answer that skips the rest) posts to the Pages Function `functions/api/prepare.ts` (Turnstile action `prepare`), which forwards `{ lead: { id, email }, answers }` to flow **F18 "Pre-call questionnaire"** via the Cloudflare var `PREPARE_FLOW_URL` (Production and Preview, set 28 Dec). F18 matches the pipeline row on email (and id when the link has one, else the newest row), appends the answers to Notes, fills Team size, Enquiry sources, Quote time, Invoice chasing, Accounting software, Retype details, Know numbers, and tells Mitch in Teams.
- **F3 now emails the questionnaire link straight to the prospect when they book, with no Approvals step** (Mitch's call, 27 Dec: the second approved exception to "nothing reaches a client without Approvals"). Skipped if Notes already has "Pre-call questionnaire". One reminder 3 hours before if booked more than 6 hours ahead and still not done. The 30 minute Teams reminder rereads the row.
- F3 and F18 were imported 28 Dec from `SOL_ONLY=F3_,F18_ python3 build.py --xero` (SOL_ONLY takes a comma list).

### Text alerts and approve by text (29 Dec, branch text-alerts, NOT yet imported). F19 is "F19 Prospect import" (its own solution MediawiseProspectImport, from the prospect saves task), so the text flows are F20 to F22.

- **F20 "Text Mitch"** (child flow, solution id d482b832-4309-56ca-a511-b9e42b6386d5): callers use `text_mitch()` in build.py. Answers the caller at once, holds non urgent texts 9 pm to 7 am Brisbane, then Mobile Message SendSms to `MITCH_MOBILE` (61409265711) from `MM_SENDER`. Ref `approve-<Approvals ID>` means a YES or NO reply acts on that draft; otherwise `alert`.
- Texts to Mitch from: F3 (booking without the form, call in 30 min), F7 and F16 (payments, unmatched Stripe payment), F13 (preview of every NEW Pending draft, skipped for F14 drafts; SMS refusals and failures), F14 (new enquiry with the first text ready to approve). F15 texts on accept through `text_mitch_direct()` (its live id 5507f8de is not the solution id, so that step is added in the designer, not imported).
- **F21 "SMS replies"** (HTTP, URL in Cloudflare var `SMS_INBOUND_FLOW_URL`): fed by `functions/api/sms-inbound.ts`, which checks Mobile Message's X-MM-Signature (HMAC SHA-256 of "timestamp.raw body", var `MM_WEBHOOK_SECRET`, max 5 minutes old). From Mitch's mobile: YES or Y approves, NO or N rejects a Pending draft ("YES 42" names the draft; otherwise Mobile Message's original_custom_ref). From anyone else: appended to the matching pipeline row's Notes, STOP sets the "SMS opt out" column (if it exists), and Mitch gets a text and a Teams post.
- **F22 "Morning text"**: weekdays 7:30 am, count and age of Pending drafts; Mondays also Mobile Message credit below `LOW_CREDIT` (50).
- No client is texted by any of this. Client texts still go through Approvals and F13.
- Import file: `SOL_ONLY=F3_,F7_,F13_,F14_,F16_,F20_,F21_,F22_ python3 build.py --xero`. Setup steps (Mitch's): import, check each flow is On and F20's Run only users connection, F15 designer step, merge the branch, set the two Cloudflare vars, Mobile Message signing secret and inbound webhook URL https://mediawisesolutions.au/api/sms-inbound, then the TEST enquiry check.

### HubSpot logging and client journey fixes (29 Dec, branch hubspot-log-and-journey, NOT yet imported)

- Split: Power Automate does the work from the enquiry onward; HubSpot (account 444059314, Starter) holds each prospect's history. Only Power Automate writes to HubSpot. Plan doc: https://claude.ai/artifact/VSjDHu5PHYMH4PsSuNot2c
- **F27 "Chat booked (HubSpot)"** (31 Dec, `hubspot_flows.py`, every 5 min, one run at a time): reads meetings booked on a HubSpot scheduling page (source MEETINGS_PUBLIC or MEETINGS_EMBEDDED; the only page is "20 Min Discovery", https://meetings-ap1.hubspot.com/mws/20-min-discovery; add a title or page filter if a second public page is ever made) created in the last hour, so a failed run or a late search index is caught up. The contact's newest "Mediawise journey" deal makes it idempotent: none or Lost makes a deal at Chat booked (Deal source Booked call, Offer from Fix first); New lead, Contacted or Nurture moves it to Chat booked; anything else is left alone. Only a made or moved deal sets lifecycle SQL, moves a matching Lists row to Discovery booked (until F1W/F2/F13/F14 move to deals) and tells Mitch (Teams card and text with the booking answers). **F28 "Chat reminder (HubSpot)"** (every 5 min): chats starting 30 to 35 minutes after the run, not cancelled, get a Teams reminder and a text. Together they replace F3 once the site books through HubSpot: turn F3 off then. The booking form asks fix first, team size, enquiry sources, quote turnaround, invoice chasing, accounting software (contact properties), so there is no questionnaire email.
- `ops/flows/hubspot_flows.py`: **F24 "Log to HubSpot"** (child flow, callers use `log_hubspot()` in build.py), **F25 "Approvals to HubSpot"** (new Approvals row -> note on the contact; auto approves the post-accept deposit email, subject "Thanks, next step: your deposit"), **F26 "Pipeline to HubSpot"** (new or changed Pipeline row -> contact, contact property `pipeline_stage`, lifecycle, company `outreach_status`, note on a stage change). F25 never writes to an Approvals row otherwise, so F11 and F13 can't be retriggered into a second send.
- Logging calls: F11 (sent email, rejected), F13 (sent text, not sent), F3 (questionnaire email and reminder), F18 (answers), F21 (reply by text).
- Connector "HubSpot Mediawise" swagger is now in the repo: `ops/hubspot/hubspot.swagger.json` (adds UpdateContact, UpdateCompany, CreateNote, CreateEmail, CreateCommunication). `HS` in build.py; same connection reference name as F23.
- Journey: F14 alerts at once, drafts the first text only if not booked after 2 hours (no run limit, each run waits). F14 files the first text under agent Other (30 Dec, so the Mac outreach agent, which skips leads with any Outreach row, still drafts the email); F13 finds it by Reasoning "New enquiry with a mobile number." and skips it if the lead has booked. Texts and nudge emails keep the direct Bookings link on purpose: /contact/#book makes a lead fill the form again. F3 matches by email or mobile. F16 sets Onboarding, matches `client_reference_id` (= Accept token) first. F6W sets Build (designer edit live). Site: calendar iframe under the enquiry form, questionnaire by email only (about 5 minutes), Pricing and automation pages say Book a 20 minute chat (no public deposit buttons), agreement page shows the proposal without a code, one code at accept, Pay your deposit button with the token as client_reference_id.
- Import file: `SOL_ONLY=F3_,F4_,F11_,F13_,F14_,F16_,F18_,F21_,F24_,F25_,F26_ python3 build.py --xero`. Setup steps: /mnt/project-files/power-automate/hubspot-logging/SETUP.md (HubSpot property pipeline_stage, connector update, import, F24 Run only users, F6W designer edit).

### Offers (AUD, ex GST)

| Offer | Setup | Deposit | Stripe link |
|---|---|---|---|
| 01 Never miss an enquiry | $1,950 | $975 | https://book.stripe.com/aFa28teHl5GegxJ5OBf7i02 |
| 02 Quotes out the same day | $2,950 | $1,475 | https://book.stripe.com/dRm5kFgPt4Ca6X91ylf7i03 |
| 03 Get paid faster | $1,450 | $725 | https://book.stripe.com/5kQaEZ0QvfgOa9lfpbf7i04 |
| 04 Onboarding on autopilot | $2,950 | $1,475 | https://book.stripe.com/cNifZj1Uz5Gecht4Kxf7i05 |
| 05 Monday morning numbers | $2,450 | $1,225 | https://book.stripe.com/aFa5kF8iX0lU95h4Kxf7i06 |
| Starter bundle | $2,950 | $1,475 (50%) | https://book.stripe.com/4gMdRbeHl9Wu1CPccZf7i07 |
| Growth bundle | $5,450 | $2,180 (40%) | https://book.stripe.com/4gM5kFar5c4C1CPfpbf7i08 |
| Full system bundle | $9,750 | $3,900 (40%) | https://book.stripe.com/bJe3cx42Hb0y81d3Gtf7i09 |

### Care plan links (created 26 Nov, live, kept off the public site)

Monthly subscriptions, `tax_behavior: exclusive`, GST added at checkout, business name and billing address collected. 3 month minimum is stated at checkout, not enforced by Stripe, so cancel by hand if needed. Send the link at go live (it charges straight away). Links are in `carePlanLinks` in `app/lib/content.ts`.

| Plan | Per month ex GST | Link |
|---|---|---|
| 01 Never miss an enquiry | $195 | https://buy.stripe.com/00waEZ2YDgkSbdp0uhf7i0a |
| 02 Quotes out the same day | $195 | https://buy.stripe.com/00wbJ342H0lUftF1ylf7i0b |
| 03 Get paid faster | $145 | https://buy.stripe.com/3cIeVf2YDfgOgxJ7WJf7i0c |
| 04 Onboarding on autopilot | $195 | https://buy.stripe.com/14AeVf0Qv5GeepBdh3f7i0d |
| 05 Monday morning numbers | $295 | https://buy.stripe.com/14A28tar59Wua9lccZf7i0e |
| Starter bundle | $295 | https://buy.stripe.com/7sYeVffLp2u26X990Nf7i0f |
| Growth bundle | $445 | https://buy.stripe.com/cNifZjfLpecKbdp4Kxf7i0g |
| Full system bundle | $695 | https://buy.stripe.com/9B614p7eT7Om5T5dh3f7i0h |

### Stripe

- Live account `acct_1ObOSfS0NVGGcfVp`.
- All 8 deposit prices are `tax_behavior: exclusive`, which is "Include tax in price: No".
- The AU GST registration is active, so GST (10%) is added at checkout once the customer enters a billing address. Verified with a tax calculation: $975 becomes $1,072.50.
- Don't recreate prices. That creates new links, and all 8 links on the site would need swapping.

### Decisions (26 Nov)

- Campaign: 30 day run from 30 Nov, $1,500 ad budget, leading with offer 03 then 01. Landing page is `/get-paid-faster-chat/` (noindex, chat first, no deposit button above the fold). UTM tags (`utm_source`, `utm_campaign`, `utm_content`) pass into the Jotform hidden fields via `app/components/EnquiryForm.tsx`; the fields map to Source, Campaign and the Ad note in the pipeline. Naming rules: lowercase, underscores, source = channel and medium (for example `linkedin_dm`, `google_cpc`).
- 29 Nov: the campaign line above is a decision only. No ads are known to be booked or running, so don't say they are starting. Draft plan awaiting Mitch's approval (proposes Meta, two bursts from 7 Dec): https://claude.ai/artifact/S1yumQz5tLkyHtYSDbZ5Hw
- Final payment (50% at go live) is a Xero invoice from F8, with F7 ticking it paid. Deposits stay on Stripe.
- Referral partners (accountants and bookkeepers): 10% of the setup price on a sold build. Draft terms before using.
- SMS: provider is **Mobile Message** (API). Account username UzBH0Z; the password is entered by Mitch only, never stored in the repo or chat. Plan: a Power Platform custom connector (HTTP basic auth, Mitch types the credentials into the connection dialog) so flows and F11 can send SMS. SMS drafts go through Approvals (Channel SMS) like email. Site wording keeps "email and SMS" until it is live.
- LinkedIn and Google profile links are in the footer and the organisation `sameAs` (26 Nov).

### Website to do

- [x] Deposit buttons now read "Pay $975 + GST deposit" (live 26 Nov).
- [x] Stripe business website changed to https://mediawisesolutions.au (28 Nov; public details follow it). Still on .com.au in Stripe: the account display name and the account representative email (mitch@mediawisesolutions.com.au). Mitch to decide. Public details had no support email, privacy policy or terms URL (28 Nov). The site has /privacy/, /terms/ and, from 8 Dec, /support/.
- [x] Checkouts checked 28 Nov: offer 03 deposit $725 + $72.50 GST = $797.50; offer 03 care plan $145 + $14.50 = $159.50 a month, 3 month minimum shown. Deposit links also offer Afterpay, Zip and Klarna (Mitch's call whether to keep).
- [x] Jotform enquiry form: source, utm_campaign and utm_content are hidden (checked 26 Nov).
- [ ] Content marketing strategy doc (12 articles): https://claude.ai/artifact/7juvdwr9GSmBiGj5Djr4cR

## 2. Business automation (Power Automate)

The full plan is the "Mediawise Operating System: Automation Blueprint" doc: https://claude.ai/artifact/8Tf3YBpZEmUrQuYbcbTgtw

### Environment

- Power Automate environment `Default-dbaeb5b4-5314-4b81-a5da-a5412217d466`. Mitch has Premium.
- Magnetism Xero connector is connected (27 Nov). Xero organisation and tenant ID: `df0ff73d-d175-4c60-bc49-4097e1191771` (Mediawise Solutions, AUD). Sales account code 200. Magnetism only accepts full addresses starting `https://api.xero.com/api.xro/2.0`. Its "Send an HTTP request to Xero" action (`send-http-request`) takes `xero-tenant-id`, `body/method`, `body/uri`, `body/headers` (list of name and value pairs) and `body/body` (text). Confirmed 28 Nov from a working action; the old guess (`method`, `uri`) was rejected on import.
- Not set up yet:
  - SMS connector (Mitch is setting it up).
- Pipeline list: "Mediawise Pipeline", a Microsoft List in Mitch's OneDrive site https://mediawisesolutions667-my.sharepoint.com/personal/mitch_mediawisesolutions_au
- OneDrive folders:
  - `Documents/Templates` holds the Mediawise Results Report Template.docx.
  - `Documents/Clients/<Business>` holds one folder per client, created by F6.
- The OneDrive site time zone is US Pacific, so date-only values are stored as 08:00Z. Dates still read correctly. Offer to switch it to Brisbane; it's Mitch's setting, so ask first.

### Pipeline list columns (internal names)

| Column | Internal name | Notes |
|---|---|---|
| Title | Title | Business name |
| Contact name | field_1 | |
| Email | field_2 | |
| Mobile | field_3 | Text |
| Industry | field_4 | |
| Source | field_5 | |
| Campaign | field_6 | |
| Biggest time drain | field_7 | |
| Offer interest | field_8 | Choice |
| Stage | field_9 | Choice: New lead, Contacted, Discovery booked, Proposal sent, Won, Onboarding, Build, Live, Care plan, Lost, Nurture |
| Next action date | field_10 | |
| Proposal value ex GST | field_12 | Currency |
| Care plan per month ex GST | field_13 | Currency |
| Agreement status | field_14 | Choice |
| Xero contact ID | field_15 | Text |
| Deposit paid | field_16 | Choice (fill in). Flows write "Yes", not true |
| Final paid | field_17 | Choice (fill in). Flows write "Yes", not true |
| Kickoff date | field_18 | |
| Go live date | field_19 | |
| Baseline | field_20 | Note |
| 30 day result | field_21 | Note |
| Client folder | field_22 | Text URL |
| Notes | field_24 | |

Column titles have NO brackets ("Proposal value ex GST", not "(ex GST)"). Every Choice column allows fill in values and has no fixed choices. Currency values arrive as numbers: never wrap them in `empty()` (Power Automate refuses it); use `greater(float(coalesce(x,0)),0)`.

### Ops portal (built 28 Nov)

Four lists and the dashboard page are on the **Mediawise team site** https://mediawisesolutions667.sharepoint.com/sites/MediawiseSolutions (moved there 28 Nov, with Mitch's OK, so the page can show them live). Pipeline stays in the OneDrive site and stays the sales record.

- **Mediawise Ops page** (file name Mediawise-Portal.aspx): https://mediawisesolutions667.sharepoint.com/sites/MediawiseSolutions/SitePages/Mediawise-Portal.aspx
  Banner (SiteAssets/mediawise-ops-banner.png), tool links, live list web parts (open tasks, agents waiting, jobs due, prospects to approve), jobs board, agent log. Buttons in the lists: Mark done, Approve, Resolve (column formatting).
- **Teams:** one tab, `Mediawise Ops`, in the Mediawise Solutions team, General channel.
- 28 Nov, Mitch approved: the first OneDrive copies of the four lists went to that site's recycle bin (recoverable for a limited time), the five old Teams list tabs were removed, the team was set to **Private** (members: Mitch and the Global Admin account) and the site theme changed to SharePoint's Teal.
- A SharePoint page can't embed OneDrive lists (`frame-ancestors`), which is why the lists moved.

| List | Column (internal name) | Type |
|---|---|---|
| Mediawise Jobs | Title (client business) | Text |
| | Offer (Offer) | Choice, fill in allowed: the five offers, three bundles, Bespoke |
| | Stage (Stage) | Choice: Won, Onboarding, Build, Live, Care plan, Done. Default Won |
| | Setup value ex GST (SetupValue) | Currency |
| | Care plan per month ex GST (CarePlanMonthly) | Currency |
| | Kickoff date (KickoffDate), Go live date (GoLiveDate), Next action date (NextActionDate) | Date |
| | Next action (NextAction), Client folder (ClientFolder) | Text |
| | Pipeline ID (PipelineID) | Number, the Pipeline row ID |
| | Notes (Notes) | Note |
| Mediawise Prospects | Contact name (ContactName), Contact email (ContactEmail), Industry, Location, Source | Text |
| | Fit score (FitScore) | Number 1 to 5 |
| | Status (Status) | Choice: New, Drafted, Approved, Sent, Replied, Booked, Passed. Default New |
| | Draft first message (DraftFirstMessage), Notes | Note |
| Mediawise Agent Log | Title (one line summary), Needs from Mitch (NeedsFromMitch) | Text |
| | Agent (Agent) | Choice: BDM, Marketing and research, Automation engineer |
| | Details (Details) | Note |
| | Resolved (Resolved) | Yes/No, default No |
| | Run date (RunDate) | Date |
| Mediawise Tasks | Owner (Owner) | Choice: Mitch, BDM, Marketing, Automation. Default Mitch |
| | Due date (DueDate) | Date |
| | Detail (Detail) | Note |
| | Status (Status) | Choice: Open, Done. Default Open |

Views: Jobs `Board` (by Stage) and `Due in 3 days` (Next action date up to today plus 3, not Done); Prospects `Awaiting approval` (Drafted); Agent Log `Needs you` (Needs from Mitch filled, not Resolved); Tasks `Open for Mitch` (owner Mitch, not Done). Jobs Next action date and Tasks Due date have column formatting that highlights overdue dates (turns on about midnight Brisbane after the date while the site stays on US Pacific; not yet seen on a real row).

Planned agents, none scheduled yet (one row each in Agent Log): BDM (Mondays, finds prospects, fit scores, drafts first messages, nothing sent without approval), Marketing and research (Fridays, campaign brief, research, next article), Automation engineer (daily, flow runs and open flow items).

### Flows

`ops/flows/build.py` generates the legacy import zips for every flow (`python3 build.py`, output in `ops/flows/dist/`, ignored by git). `python3 validate.py` checks them. `build.py --xero` builds F4, F7 and F8 once `XERO_TENANT_ID` is set. Full steps and test checklists are in `ops/README.md`. F5 is a spec only: `ops/specs/F5_Won.md`. SMS steps in F1 and F2 stay off until `SMS_PROVIDER` is set. Review link: set `REVIEW` in the config block.

28 Nov: the six hardened flows were imported with Update and switched back on. F4, F7 and F8 were imported as new flows; F7 is on, F4 and F8 are off until tested with a dummy row.

How the flows are written:
- Every flow looks up columns by display title at run time (column map), so internal names aren't hard coded.
- `safe_fields` writes only the columns that exist, and skips Number and Currency columns unless the caller asks for them (only `jobs_upsert` does, with real numbers).
- F7 and F8 create or update the Mediawise Jobs row, matched on Pipeline ID (`jobs_upsert` in `build.py`, details in `ops/README.md`). Deposits go through Stripe, so without a Xero "Deposit" invoice the job row first appears at go live.
- Jotform webhooks arrive as multipart, and `rawRequest` keys come doubled (`q2_q2_textbox0`). The `G()` and `g()` helpers coalesce all key variants.
- Never use `createArray()` with no arguments. Use `json('[]')`.
- Dates written to lists come from `local_date()` (Brisbane). Plain `utcNow()` dates are a day early before 10am.
- F4 and F8 run one at a time (trigger concurrency 1), so a slow run can't create a second quote or invoice.
- Flow emails are sent from the shared mailbox `notifications@mediawisesolutions.au` with Reply To set to Mitch (`SENDER` in `build.py`, 29 Nov). F7 sends no email. Test data must only ever use mitch@mediawisesolutions.au as the recipient.

Deploying an updated flow:
1. Go to make.powerapps.com, then flows/import (Import Package Legacy). Open it on make.powerapps.com directly: on make.powerautomate.com the import page sits in a frame the browser tools can't reach. The browser upload only takes files Mitch has attached in chat, so send him the zips and ask him to drag them back in.
2. Set the flow resource to "Update" and pick the existing flow.
3. Pick the existing SharePoint (MWS), Teams and Outlook connections.
4. **Import switches the flow OFF.** Turn it back on afterwards.

| Flow | ID | Status |
|---|---|---|
| F1 New lead | 8fa5238a-1ed1-4a90-b9ad-70e4462af89b | Working. Jotform enquiry webhook, creates the row, Teams alert. |
| F2 Lead nudge | 3f0b96ec-ab0c-49b3-b2cf-bae8af0a8e39 | Runs daily at 8am with no errors. The email path is not yet proven with a real day 1 lead. |
| F3 Discovery booked | 9601d8ee-255c-4dd9-821c-33cc1ec73061 | Working. Calendar trigger with split-on, prep email, Teams reminder. |
| F6 Onboarding received | 0fd31e02-772a-4ad3-b065-1aece3980f20 | Working. Jotform webhook added 28 Nov and tested end to end (TEST Webhook Check: folder, answers file, access email all correct). |
| F9 Results report | 41de8c8a-d3fe-459c-a097-50c718f72e58 | Working. Runs daily at 8:20am. Draft on day 30, then a client email with the report attached once "30 day result" is filled. |
| F10 Monday numbers | 57c08d34-dc32-42e2-9800-d6eb26a95163 | Working. Column names fixed on 25 Nov. |
| F4 Proposal sent, F7 Payment received, F8 Go live | F4 0de1d48b-b332-4dd3-8cc5-13fd9230fe07, F7 265c0cb1-d140-4c9f-bdb5-9240735615fa, F8 f7f08b96-c0cf-41fe-8b36-2ee126c2bf29 | Imported 28 Nov. First F4 test run failed: `empty()` on the Currency column. Fixed in code with F7's Yes fix (commit after 5b6bb14); the rebuilt zips still need importing with Update. F7 ON (old version). F4 and F8 OFF. Test row "TEST Xero Check" (pipeline id 4, Proposal sent, $100, Mitch's email) is waiting for the F4 retest. F8 creates an AUTHORISED invoice and emails it, so its live test needs Mitch's OK. F8 go live invoice is 50% of setup up to $5,000 and 30% above. |
| F5 Won | | Spec only, `ops/specs/F5_Won.md`, needs Mitch's answers. |

### Automation to do

- [x] **F6 webhook** added by Mitch 28 Nov and tested. The URL lives only in Jotform and F6's trigger; never commit it.
- [x] **Google review link** (7 Dec): profile verified, `REVIEW` set to https://g.page/r/CcGJKzY-rve-EBM/review (fixed 8 Dec: the real Google profile is on Mitch's PERSONAL Google account, business.google.com/u/1, store code 08450802974017327186; the spare Basket supplier listing on the Mediawise account had its content and managers removed 8 Dec), F9 re-imported.
- [ ] **Uploads.** If Jotform requires login to view uploads, F6 lists the upload links in Teams instead of saving them.
- [x] **Test data cleanup** (26 Nov, Mitch approved): deleted the two TEST OneDrive folders (recycle bin), 3 test calendar events and 8 test email copies (Deleted Items). 28 Nov: pipeline rows 1 to 3 (recycle bin), all 12 test Jotform submissions (Jotform trash), `Clients/TEST Webhook Check` (recycle bin) and tonight's test email (Deleted Items) also cleared. SharePoint REST from the browser tab works for list and folder changes; Jotform inbox for submissions.
- Original list:
  - Pipeline row 3 "TEST Flow Check" (now Live, care plan $295) and junk rows 1 and 2.
  - OneDrive folders `Clients/TEST Onboarding Check` and `Clients/TEST Flow Check`.
  - Test calendar events on 25 Nov.
  - Test emails ("Before our chat", "One thing before we kick off", "Your 30 day results", "Monday numbers").
  - Test Jotform submissions.
  - 28 Nov webhook test: OneDrive folder `Clients/TEST Webhook Check`, the "One thing before we kick off" email to Mitch, and its Jotform submission.
- [x] **Imports done 28 Nov.** Six hardened flows updated and on. F4, F7, F8 created; F7 on, F4 and F8 off pending the dummy row test.
- [x] **F4, F7 imported and ON (4 Dec, solution route);** F4 test passed and test data cleaned up. Still to do: re-import the solution so F8 gets the DRAFT invoice change, then F8 live test only with Mitch's OK.
- [x] **Campaign page** /get-paid-faster-chat/ live on production with noindex; UTM tags reach the Jotform hidden fields (q9, q10, q11). Checked 28 Nov.
- [ ] **Referral terms** drafted 28 Nov: https://claude.ai/artifact/Kf5iqQ1N9a7dusvfjAA58c (4 open questions for Mitch at the end).
- [ ] **F5**: decisions 1 (Stripe deposits) and 5 (Offer interest column exists) are settled. Still open: a real Jotform Sign completion email (none in the inbox yet), client folder template (default: none, F6 keeps making folders), Planner or task list in Teams (default: Teams).
- [ ] **SMS steps in F1 and F2** need a ClickSend or Twilio connector.
- [ ] **29 Nov end to end test (in progress).** Landing pages and F1 passed (rows TEST Campaign LinkedIn, Google, Offer01; pipeline ids 5 to 7; recipients mitch@mediawisesolutions.au only). F7 on and runs. F4: first Xero contact lookup hung for 9 minutes with nothing written; run cancelled and F4 switched off. Rebuilt F4 and F8 have retries off so the error shows. A second run on the old version also hung (cancelled, F4 off, no Xero contact made). Waiting on Mitch to import F1, F2, F3, F4, F6, F9, F10 (newest build). Import F8 only after F4 works.
- [x] **Booking page (1 Dec).** New Microsoft Bookings (shared) page, set up with Mitch: https://bookings.cloud.microsoft/book/MediawiseSolutions1@mediawisesolutions.au/ . Customised 1 Dec at Mitch's request: Brisbane time zone, Mon to Fri 9 to 5, 12 hours notice, 28 days ahead (F3 times out past 30), 10 minute gap, meeting invite to customer, staff choice off, phone and Business name compulsory, "most time" question optional, address off, confirmation and 1 day reminder wording, navy #223447, phone and website shown, staff name spelt Harris. After changing the time zone, the opening hours had to be saved again before times showed correctly.
- [ ] **Switch to the new booking link.** Changed in `app/lib/content.ts` and `ops/flows/build.py` on `redesign` (1 Dec). Still to do: push `website-rebuild` (needs Mitch's OK), import the rebuilt F2 zip, change the Jotform thank you screen link, make a test booking to prove F3 matches it, then retire the old Bookings with me meeting type. 25 and 28 Dec are still bookable.
- [ ] **Booking gap.** Someone who books a chat without sending the form gets no pipeline row or prep email (F3 only matches existing rows).
- [ ] **Deploy the campaign tag fix** (on `redesign`, not live): tags were lost when an ad landed on a page without the form. Needs Mitch's OK to push `website-rebuild`.
- [x] Local `npm run build` works again: `_backup_*` is excluded in `tsconfig.json` (29 Nov).
- [x] **Ops portal** lists, views, seed tasks, Mediawise Ops page and Teams tab (28 Nov). Open items for Mitch now live in Mediawise Tasks.
- [x] **Schedule the three agents** (7 Dec): BDM Mondays (`ops/agents/bdm.md`), marketing Fridays (`marketing.md`), health check weekdays (`health.md`). All post to Approvals addressed to Mitch only; nothing writes to Prospects or Agent Log.

## Website chat, Azure route (2 Jan 2027, PR for branch website-chat-azure)
- `app/components/SiteChat.tsx` (chat button and panel, in `app/layout.tsx`) talks to the Pages Function `functions/api/chat.ts`. The chat only shows when `GET /api/chat` says it's on.
- The Function calls a Claude model in Microsoft Foundry (Messages API, `x-api-key`), default deployment `claude-haiku-5-5`, with the site's own `/llms-full.txt` as its knowledge. Tools: free times, book the 20 minute chat, send to Mitch, through flows F29W, F30W, F31W (HTTP copies of F29 to F31, built by `ops/flows/agent_flows.py`).
- Cloudflare Pages variables (Production and Preview separate, redeploy after changes): `FOUNDRY_API_KEY` (secret), `FOUNDRY_BASE_URL` (https://RESOURCE.services.ai.azure.com/anthropic), optional `FOUNDRY_DEPLOYMENT`, `CHAT_FREE_TIMES_URL`, `CHAT_BOOK_URL`, `CHAT_SEND_URL` (flow trigger URLs, secrets), optional `CHAT_SESSION_SECRET`, `CHAT_DAILY_LIMIT` (default 400 model calls a day), `CHAT_ENABLED=off` to turn it off. The KV binding `CHAT_KV` is required for live replies: it holds each session's message count and booked or sent flags and the daily caps. Without it, or if KV errors, the chat gives no live replies.
- Without `FOUNDRY_API_KEY` (or without `CHAT_KV`) the chat shows a stand-in reply on preview addresses only and stays hidden on the live site.
- Limits: Turnstile (action `chat`) before the first message, signed 45 minute session, 20 visitor messages of 800 characters, max_tokens 700, booking and sending only when the chat's last message ended "Shall I go ahead?" and the reply is a clear yes with no no, not or wait, one booking and two messages to Mitch a session (kept in KV, so a replayed token can't get round them).
