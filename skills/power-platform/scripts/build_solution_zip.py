#!/usr/bin/env python3
"""Builds one unmanaged solution zip that the user imports in make.powerapps.com: tables, cloud flows, connection
references, environment variables and (optionally) the canvas app packed by modern-power-apps. Nothing to run
on their side: they import the zip, picks the connections in the wizard and fills in the environment variables.

usage: build_solution_zip.py <solution.json> <out.zip>

solution.json (paths relative to the json file):
{
  "solution":  {"uniqueName": "InventoryManager", "displayName": "Inventory Manager", "version": "1.0.0.1",
                "description": "..."},
  "publisher": {"uniqueName": "abc", "displayName": "ABC", "prefix": "abc", "optionPrefix": 10000},
  "appZip": "build/InventoryManager_app.zip",          optional: zip from modern-power-apps pack_solution.py
  "tables": [{
      "logical": "abc_cleanuplog", "label": "Cleanup log", "plural": "Cleanup logs", "description": "...",
      "primaryName": {"logical": "abc_name", "label": "Name", "maxLength": 200},
      "columns": [
        {"logical": "abc_resourceid", "label": "Resource ID", "type": "text", "maxLength": 100},
        {"logical": "abc_reason", "label": "Reason", "type": "memo", "maxLength": 4000},
        {"logical": "abc_duedate", "label": "Due date", "type": "date"},             date only
        {"logical": "abc_startedon", "label": "Started on", "type": "datetime"},     date and time (user local)
        {"logical": "abc_result", "label": "Result", "type": "choice",
         "options": [[100000000, "Succeeded"], [100000001, "Failed"]]}],
      "required": ["abc_resourceid"]}],                  optional: columns that are business required
  "flows": [{"id": "<fixed guid>", "name": "Inventory - Query resources", "definition": "flows/x.json"}],
  "connectionReferences": [{"logicalName": "abc_InventoryDataverse", "displayName": "Inventory - Dataverse",
                            "connector": "shared_commondataserviceforapps"}],
  "environmentVariables": [{"schemaName": "abc_InventoryAlertEmail", "displayName": "Inventory alert email",
                            "description": "...", "type": "String"}],
  "flowsOn": true
}

Column types: text, memo, choice (local choice), date, datetime. Lookups, whole numbers, decimals, yes/no and
global choices are not in the template yet: see references/solution-zip.md.
"""
import io, json, os, re, sys, uuid, zipfile
from xml.sax.saxutils import escape, quoteattr

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "assets", "solution-template")
spec_path, out_zip = sys.argv[1], sys.argv[2]
spec = json.load(open(spec_path, encoding="utf-8"))
base = os.path.dirname(os.path.abspath(spec_path))
errors = []


def tpl(name):
    return open(os.path.join(TPL, name), encoding="utf-8").read()


def fill(text, values):
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", str(v))
    left = set(re.findall(r"\{\{\w+\}\}", text))
    if left:
        errors.append(f"unfilled placeholders {sorted(left)}")
    return text


def attr(s):
    return escape(str(s), {'"': "&quot;"})


sol, pub = spec["solution"], spec["publisher"]
prefix = pub["prefix"]
if not re.fullmatch(r"[a-z]{2,8}", prefix):
    sys.exit("publisher prefix must be 2-8 lower-case letters")
if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", sol["version"]):
    sys.exit("version must look like 1.0.0.1")


def check_name(logical, what):
    if not re.fullmatch(rf"{prefix}_[a-z0-9_]+", logical):
        errors.append(f"{what} '{logical}' must be lower case and start with {prefix}_")


# ---------------------------------------------------------------- tables
COL = {t: tpl(f"columns/{t}.xml") for t in ("text", "memo", "choice", "date", "primaryname", "primarykey")}
entities, relationships, roots = [], [], []
for t in spec.get("tables", []):
    table = t["logical"]
    check_name(table, "table")
    required = set(t.get("required", []))
    cols = []
    pn = t["primaryName"]
    check_name(pn["logical"], "primary name column")
    cols.append(fill(COL["primaryname"], {"LOGICAL": pn["logical"], "LABEL": attr(pn["label"]),
                                          "DESCRIPTION": attr(pn.get("description", "")), "REQUIRED": "required",
                                          "MAXLENGTH": pn.get("maxLength", 100), "LENGTH": 2 * pn.get("maxLength", 100)}))
    for c in t.get("columns", []):
        check_name(c["logical"], f"column in {table}")
        v = {"LOGICAL": c["logical"], "LABEL": attr(c["label"]), "DESCRIPTION": attr(c.get("description", c["label"])),
             "REQUIRED": "required" if c["logical"] in required else "none", "TABLE": table}
        typ = c["type"]
        if typ == "text":
            n = c.get("maxLength", 100)
            cols.append(fill(COL["text"], {**v, "MAXLENGTH": n, "LENGTH": 2 * n}))
        elif typ == "memo":
            cols.append(fill(COL["memo"], {**v, "MAXLENGTH": c.get("maxLength", 4000)}))
        elif typ in ("date", "datetime"):
            # Behavior 3 = date only, 1 = user local date and time
            cols.append(fill(COL["date"], {**v, "DATEFORMAT": "date" if typ == "date" else "datetime",
                                           "BEHAVIOR": 3 if typ == "date" else 1}))
        elif typ == "choice":
            low = int(pub["optionPrefix"]) * 10000
            for val, _ in c["options"]:
                if not low <= int(val) < low + 10000:
                    errors.append(f"choice value {val} in {c['logical']} must start with the option prefix {pub['optionPrefix']}")
            opts = "".join(
                f'              <option value="{int(val)}" IsHidden="0">\n                <labels>\n'
                f'                  <label description="{attr(label)}" languagecode="1033" />\n                </labels>\n'
                f'                <Descriptions>\n                  <Description description="" languagecode="1033" />\n'
                f'                </Descriptions>\n              </option>\n' for val, label in c["options"])
            cols.append(fill(COL["choice"], {**v, "OPTIONS": opts}))
        else:
            errors.append(f"column type '{typ}' ({c['logical']}) isn't in the template; see references/solution-zip.md")
    cols.append(fill(COL["primarykey"], {"TABLE": table, "TABLE_LABEL": attr(t["label"])}))
    ent = fill(tpl("entity.xml"), {"TABLE": table, "TABLE_LABEL": attr(t["label"]), "TABLE_PLURAL": attr(t["plural"]),
                                   "TABLE_DESCRIPTION": attr(t.get("description", "")), "COLUMNS": "".join(cols)})
    entities.append(re.sub(r'^\s*<Entity xmlns:xsi="[^"]+">', "<Entity>", ent))
    relationships.append(fill(tpl("relationships.xml"), {"TABLE": table}))
    roots.append(f'      <RootComponent type="1" schemaName="{table}" behavior="0" />\n')

# ---------------------------------------------------------------- connection references
refs = spec.get("connectionReferences", [])
by_connector = {}
conn_xml = ""
for r in refs:
    if not r["logicalName"].startswith(prefix + "_"):
        errors.append(f"connection reference {r['logicalName']} must start with {prefix}_")
    by_connector[r["connector"]] = r["logicalName"]
    conn_xml += (f'    <connectionreference connectionreferencelogicalname="{r["logicalName"]}">\n'
                 f'      <connectionreferencedisplayname>{escape(r["displayName"])}</connectionreferencedisplayname>\n'
                 f'      <connectorid>/providers/Microsoft.PowerApps/apis/{r["connector"]}</connectorid>\n'
                 '      <iscustomizable>1</iscustomizable>\n      <promptingbehavior>0</promptingbehavior>\n'
                 '      <statecode>0</statecode>\n      <statuscode>1</statuscode>\n    </connectionreference>\n')

# ---------------------------------------------------------------- flows
on = spec.get("flowsOn", True)
workflow_xml, extra_files = "", {}
for f in spec.get("flows", []):
    wid = str(uuid.UUID(f["id"]))
    defn = json.load(open(os.path.join(base, f["definition"]), encoding="utf-8"))
    used = {}
    for m in re.finditer(r'"apiId":\s*"/providers/Microsoft\.PowerApps/apis/([^"]+)",\s*"operationId":\s*"[^"]+",\s*"connectionName":\s*"([^"]+)"',
                         json.dumps(defn)):
        connector, key = m.groups()
        if connector not in by_connector:
            errors.append(f"flow '{f['name']}' uses {connector} but no connection reference has that connector")
        used[key] = {"runtimeSource": "embedded", "api": {"name": connector},
                     "connection": {"connectionReferenceLogicalName": by_connector.get(connector, "")}}
    clientdata = {"properties": {"connectionReferences": used, "definition": defn}, "schemaVersion": "1.0.0.0"}
    slug = re.sub(r"[^A-Za-z0-9]", "", f["name"])
    json_name = f"Workflows/{slug}-{wid.upper()}.json"
    extra_files[json_name] = json.dumps(clientdata, ensure_ascii=False, indent=2).encode("utf-8")
    workflow_xml += f"""    <Workflow WorkflowId="{{{wid}}}" Name={quoteattr(f["name"])}>
      <JsonFileName>/{json_name}</JsonFileName>
      <Type>1</Type>
      <Subprocess>0</Subprocess>
      <Category>5</Category>
      <Mode>0</Mode>
      <Scope>4</Scope>
      <OnDemand>0</OnDemand>
      <TriggerOnCreate>0</TriggerOnCreate>
      <TriggerOnDelete>0</TriggerOnDelete>
      <AsyncAutodelete>0</AsyncAutodelete>
      <SyncWorkflowLogOnFailure>0</SyncWorkflowLogOnFailure>
      <StateCode>{1 if on else 0}</StateCode>
      <StatusCode>{2 if on else 1}</StatusCode>
      <RunAs>1</RunAs>
      <IsTransacted>1</IsTransacted>
      <IntroducedVersion>1.0.0.0</IntroducedVersion>
      <IsCustomizable>1</IsCustomizable>
      <BusinessProcessType>0</BusinessProcessType>
      <IsCustomProcessingStepAllowedForOtherPublishers>1</IsCustomProcessingStepAllowedForOtherPublishers>
      <PrimaryEntity>none</PrimaryEntity>
      <LocalizedNames>
        <LocalizedName languagecode="1033" description={quoteattr(f["name"])} />
      </LocalizedNames>
    </Workflow>
"""
    roots.append(f'      <RootComponent type="29" id="{{{wid}}}" behavior="0" />\n')

# ---------------------------------------------------------------- environment variables
EV_TYPES = {"String": 100000000, "Number": 100000001, "Boolean": 100000002, "JSON": 100000003}
for ev in spec.get("environmentVariables", []):
    if ev.get("type", "String") not in EV_TYPES:
        errors.append(f"environment variable type {ev.get('type')} not supported (String, Number, Boolean, JSON)")
        continue
    d = ev.get("description", ev["displayName"])
    extra_files[f"environmentvariabledefinitions/{ev['schemaName']}/environmentvariabledefinition.xml"] = (
        "﻿" + f"""<environmentvariabledefinition schemaname="{ev['schemaName']}">
  <description default={quoteattr(d)}>
    <label description={quoteattr(d)} languagecode="1033" />
  </description>
  <displayname default={quoteattr(ev['displayName'])}>
    <label description={quoteattr(ev['displayName'])} languagecode="1033" />
  </displayname>
  <introducedversion>1.0.0.0</introducedversion>
  <iscustomizable>1</iscustomizable>
  <isrequired>0</isrequired>
  <secretstore>0</secretstore>
  <type>{EV_TYPES[ev.get('type', 'String')]}</type>
</environmentvariabledefinition>""").encode("utf-8")
    roots.append(f'      <RootComponent type="380" schemaName="{ev["schemaName"]}" behavior="0" />\n')

if errors:
    sys.exit("NOT BUILT\n  " + "\n  ".join(errors))

# ---------------------------------------------------------------- base: the app zip, or an empty solution
files, info_tpl = {}, None
if spec.get("appZip"):
    z = zipfile.ZipFile(os.path.join(base, spec["appZip"]))
    files = {i.filename: z.read(i.filename) for i in z.infolist()}
    info_tpl = z.infolist()[0]
    sol_xml = files["solution.xml"].decode("utf-8-sig")
    if f"<UniqueName>{sol['uniqueName']}</UniqueName>" not in sol_xml or f"<CustomizationPrefix>{prefix}<" not in sol_xml:
        sys.exit("appZip was packed with another solution or publisher; pack the app with the same names")
    sol_xml = re.sub(r"<Version>[^<]+</Version>", f"<Version>{sol['version']}</Version>", sol_xml, count=1)
    sol_xml = sol_xml.replace("<RootComponents>\n", "<RootComponents>\n" + "".join(roots), 1)
    cust = files["customizations.xml"].decode("utf-8-sig")
    ct = files["[Content_Types].xml"].decode("utf-8-sig")
else:
    sol_xml = fill(tpl("solution.xml"), {
        "SOLUTION": sol["uniqueName"], "SOLUTION_NAME": attr(sol["displayName"]),
        "SOLUTION_DESCRIPTION": attr(sol.get("description", "")), "VERSION": sol["version"],
        "PUBLISHER": pub["uniqueName"], "PUBLISHER_NAME": attr(pub["displayName"]), "PREFIX": prefix,
        "OPTION_PREFIX": pub["optionPrefix"], "ROOTS": "".join(roots)})
    cust = tpl("customizations.xml")
    ct = ('<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="xml" ContentType="application/octet-stream" /></Types>')
if errors:
    sys.exit("NOT BUILT\n  " + "\n  ".join(errors))

if entities:
    cust = cust.replace("<Entities></Entities>", "<Entities>\n" + "\n".join(entities) + "\n  </Entities>", 1)
    cust = cust.replace("<EntityRelationships />", "<EntityRelationships>\n" + "".join(relationships) + "  </EntityRelationships>", 1)
if workflow_xml:
    cust = cust.replace("<Workflows></Workflows>", "<Workflows>\n" + workflow_xml + "  </Workflows>", 1)
if conn_xml:
    cust = cust.replace("  <Languages>", "  <connectionreferences>\n" + conn_xml + "  </connectionreferences>\n  <Languages>", 1)
if 'Extension="json"' not in ct:
    ct = ct.replace('<Default Extension="xml"', '<Default Extension="json" ContentType="application/octet-stream" /><Default Extension="xml"', 1)

files["solution.xml"] = ("﻿" + sol_xml).encode("utf-8")
files["customizations.xml"] = ("﻿" + cust).encode("utf-8")
files["[Content_Types].xml"] = ("﻿" + ct).encode("utf-8")
files.update(extra_files)

# Zip shaped like an export: [Content_Types].xml last, attributes copied from the app zip when there is one
order = [n for n in files if n != "[Content_Types].xml"] + ["[Content_Types].xml"]
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as out:
    for n in order:
        info = zipfile.ZipInfo(n, date_time=info_tpl.date_time if info_tpl else (2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.create_system = info_tpl.create_system if info_tpl else 0
        info.external_attr = info_tpl.external_attr if info_tpl else 0
        out.writestr(info, files[n])
os.makedirs(os.path.dirname(os.path.abspath(out_zip)), exist_ok=True)
open(out_zip, "wb").write(buf.getvalue())
print(f"written {out_zip} ({len(buf.getvalue())} bytes)")
print(f"  tables {len(entities)}, flows {len(spec.get('flows', []))} ({'on' if on else 'off'}), "
      f"connection references {len(refs)}, environment variables {len(spec.get('environmentVariables', []))}, "
      f"app {'yes' if spec.get('appZip') else 'no'}")
