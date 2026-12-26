# Builds dist/xero/Mediawise_Xero_flows_solution.zip: F4, F7, F8 as one unmanaged Power Platform solution.
# Why: the legacy package import cannot resolve custom connector operations. Solution import can.
import uuid, zipfile, json, os
from xml.sax.saxutils import escape

PREFIX = "mws"
# Everything except: HTTP trigger flows (F1W, F6W, F12: a re-created flow gets a new trigger URL, which lives in Cloudflare and on the Mac)
# and the retired Jotform flows (F1, F6).
SKIP = ("F1_", "F6_", "F1W_", "F6W_", "F12_", "F15_", "F18_")
SOL = [p for p in PKGS if not os.path.basename(p[0]).startswith(SKIP)]
ONLY = os.environ.get("SOL_ONLY")   # e.g. SOL_ONLY=F13_ builds a small solution with just that flow; SOL_ONLY=F3_,F18_ for several
if ONLY:
    SOL = [p for p in PKGS if os.path.basename(p[0]).startswith(tuple(ONLY.split(",")))]
apis = list(dict.fromkeys(a for p in SOL for a in p[3]))
refname = {a: f"{PREFIX}_{a.replace('shared_', 'shared').replace('-', '').replace('_', '')[:40]}" for a in apis}
refname = {a: f"{PREFIX}_" + "".join(ch for ch in a if ch.isalnum()).lower()[:40] for a in apis}

wf_xml, roots, files = [], [], {}
for fname, disp, definition, used in SOL:
    wid = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'mediawise.flow.' + disp)).upper()   # fixed per flow, so re-importing updates instead of duplicating
    safe = "".join(ch for ch in disp if ch.isalnum() or ch == " ").strip().replace(" ", "")
    jpath = f"Workflows/{safe}-{wid}.json"
    refs = {a: {"runtimeSource": "embedded", "connection": {"connectionReferenceLogicalName": refname[a]}, "api": {"name": a}} for a in used}
    files[jpath] = json.dumps({"properties": {"connectionReferences": refs, "definition": definition}, "schemaVersion": "1.0.0.0"}, indent=1)
    wf_xml.append(f'<Workflow WorkflowId="{{{wid.lower()}}}" Name="{escape(disp)}"><JsonFileName>/{jpath}</JsonFileName><Type>1</Type><Subprocess>0</Subprocess><Category>5</Category><Mode>0</Mode><Scope>4</Scope><OnDemand>0</OnDemand><TriggerOnCreate>0</TriggerOnCreate><TriggerOnDelete>0</TriggerOnDelete><AsyncAutodelete>0</AsyncAutodelete><SyncWorkflowLogOnFailure>0</SyncWorkflowLogOnFailure><StateCode>0</StateCode><StatusCode>1</StatusCode><RunAs>1</RunAs><IsTransacted>1</IsTransacted><IntroducedVersion>1.0</IntroducedVersion><IsCustomizable>1</IsCustomizable><BusinessProcessType>0</BusinessProcessType><PrimaryEntity>none</PrimaryEntity><LocalizedNames><LocalizedName languagecode="1033" description="{escape(disp)}" /></LocalizedNames></Workflow>')
    roots.append(f'<RootComponent type="29" id="{{{wid.lower()}}}" behavior="0" />')

cref = "".join(f'<connectionreference connectionreferencelogicalname="{refname[a]}"><connectionreferencedisplayname>{escape(NAMES[a])}</connectionreferencedisplayname><connectorid>/providers/Microsoft.PowerApps/apis/{a}</connectorid><iscustomizable>1</iscustomizable><statecode>0</statecode><statuscode>1</statuscode></connectionreference>' for a in apis)
custom = ('<?xml version="1.0" encoding="utf-8"?><ImportExportXml xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><Entities></Entities><Roles></Roles><Workflows>'
          + "".join(wf_xml) + f'</Workflows><FieldSecurityProfiles></FieldSecurityProfiles><Templates /><EntityMaps /><EntityRelationships /><OrganizationSettings /><optionsets /><CustomControls /><EntityDataProviders /><connectionreferences>{cref}</connectionreferences><Languages><Language>1033</Language></Languages></ImportExportXml>')
solxml = ('<?xml version="1.0" encoding="utf-8"?><ImportExportXml version="9.2.0.0" SolutionPackageVersion="9.2" languagecode="1033" generatedBy="CrmLive" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><SolutionManifest><UniqueName>MediawiseXeroFlows</UniqueName>'
          '<LocalizedNames><LocalizedName description="Mediawise Xero flows" languagecode="1033" /></LocalizedNames><Descriptions />'
          '<Version>1.0.0.0</Version><Managed>0</Managed><Publisher><UniqueName>mediawise</UniqueName><LocalizedNames><LocalizedName description="Mediawise" languagecode="1033" /></LocalizedNames><Descriptions />'
          f'<EMailAddress xsi:nil="true"></EMailAddress><SupportingWebsiteUrl xsi:nil="true"></SupportingWebsiteUrl><CustomizationPrefix>{PREFIX}</CustomizationPrefix><CustomizationOptionValuePrefix>72415</CustomizationOptionValuePrefix><Addresses><Address><AddressNumber>1</AddressNumber><AddressTypeCode>1</AddressTypeCode></Address></Addresses></Publisher>'
          f'<RootComponents>{"".join(roots)}</RootComponents><MissingDependencies /></SolutionManifest></ImportExportXml>')
ctypes = '<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/octet-stream" /><Default Extension="json" ContentType="application/octet-stream" /></Types>'
zp = os.path.join(OUT, "xero", f"Mediawise_{ONLY.replace(chr(44), chr(95)).rstrip(chr(95))}_only_solution.zip" if ONLY else "Mediawise_Xero_flows_solution.zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", ctypes); z.writestr("solution.xml", solxml); z.writestr("customizations.xml", custom)
    for k, v in files.items(): z.writestr(k, v)
print("built xero/Mediawise_Xero_flows_solution.zip with", len(SOL), "flows;", "connection references:", ", ".join(refname.values()))
