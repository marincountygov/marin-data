#!/usr/bin/env python3
"""Write organizations/search-index.json: one flat list of what a person can look up, for a search box.

Each entry is { "k": kind, "n": name, "a": other names, "c": a code, "w": what it is and what it is part of ("Division of Health
and Human Services"), "d": its description, "h": where it opens }. A field with nothing in it is left out, and so is a "w" that
only repeats the kind.
"kinds" lists every kind in the order a search box shows them, each with the heading for its group ("plural"), so an app
reads them from here instead of keeping its own list.
`h` is a page of Marin Pulse, relative to "base" (or a whole address, for an organization that is not the County's). The kinds:

  Organization  the County's departments and offices (output/organizations.jsonld) and the other organizations (external-organizations.jsonld)
  Program       output/programs.jsonld
  Place         every city, district, community and building (organizations/locations.json), with their other names
  Service       output/services.jsonld, opened on the Services tab of its provider's page
  Person        every person who holds a post (roles.jsonld; for now, the supervisors), opened on their own page
  Project       the projects Marin Pulse lists (projects/projects.json), with the organization that runs each
  Event         output/events.jsonld, opened on its own page

Nothing here that is not already public on a Marin Pulse page. Built from the files in output/ and projects/; do not edit by hand.

  python3 build_search_index.py           write organizations/search-index.json
  python3 build_search_index.py --check   fail if the file is out of date
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "organizations" / "search-index.json"
BASE = "https://marincountygov.github.io/marin-pulse/"


def graph(name):
    return json.loads((ROOT / "output" / f"{name}.jsonld").read_text())["@graph"]


def slug(identifier):
    return identifier.split("/")[-1]


def clip(text, n=160):
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def prop(record, property_id):
    for i in record.get("identifier", []) or []:
        if i.get("propertyID") == property_id:
            return str(i.get("value"))
    return ""


organizations = graph("organizations")
org_name = {o["@id"]: o["name"] for o in organizations}


def page_of(o):
    """An organization's page in Marin Pulse. A service area has its own folder there (urlOf in its build-organization.js)."""
    name = slug(o["@id"])
    return f"service-areas/{name.removeprefix('service-area-')}.html" if o.get("organizationClassification") == "serviceArea" else f"organization/{name}.html"


org_page = {o["@id"]: page_of(o) for o in organizations}
CLASS = {"department": "Department", "division": "Division", "serviceArea": "Service area", "office": "Office", "government": "County government", "authority": "Authority", "legislature": "Board", "court": "Court"}
entries = []

for o in organizations:
    kind = CLASS.get(o.get("organizationClassification"), "Organization")
    parent = org_name.get((o.get("parentOrganization") or {}).get("@id")) if kind == "Division" else None  # a department's parent is its service area, which can have the same name
    what = f"{kind} of {parent}" if parent else kind
    entries.append({"k": "Organization", "n": o["name"], "a": sorted(o.get("alternateName", [])), "c": prop(o, "local:marin-budget-department-code"), "w": what, "d": clip(o.get("description")), "h": org_page[o["@id"]]})

for o in graph("external-organizations"):
    if not o.get("url"):
        continue  # no page of ours and no address: nothing to open
    kind = CLASS.get(o.get("organizationClassification"), "Organization")
    entries.append({"k": "Organization", "n": o["name"], "a": sorted(o.get("alternateName", [])), "c": "", "w": kind, "h": o.get("url") or ""})

for p in graph("programs"):
    owner = org_name.get((p.get("administeredBy") or {}).get("@id"), "")
    entries.append({"k": "Program", "n": p["name"], "a": sorted(p.get("alternateName", [])), "c": "", "w": f"Program of {owner}" if owner else "Program", "h": f"programs/{slug(p['@id'])}.html"})

# Places: the list of places that have a page, with each one's other names.
locations = json.loads((ROOT / "organizations" / "locations.json").read_text())
kind_label = {k["key"]: k["singular"] for k in locations["kinds"]}
others = {r["@id"]: r.get("alternateName", []) for r in graph("jurisdictions") + graph("facilities")}
for loc in locations["locations"]:
    entries.append({"k": "Place", "n": loc["label"], "a": sorted(others.get(loc["id"], [])), "c": "", "w": kind_label.get(loc["kind"], str(loc["kind"]).title()), "h": f"places/{loc['code']}.html"})

for s in graph("services"):
    provider = (s.get("provider") or {}).get("@id")
    entries.append({"k": "Service", "n": s["name"], "a": sorted(s.get("alternateName", [])), "c": "", "w": f"Service of {org_name[provider]}" if provider in org_name else "Service", "h": org_page[provider] + "#services" if provider in org_page else ""})

roles = {}
for r in graph("roles"):
    roles.setdefault((r.get("member") or {}).get("@id"), []).append(r)
for person in graph("people"):
    mine = roles.get(person["@id"], [])
    if not mine:
        continue  # for now only people who hold a post (the supervisors) have a page
    entries.append({"k": "Person", "n": person["name"], "a": sorted(person.get("alternateName", [])), "c": "", "w": "; ".join(sorted({r["roleName"] for r in mine})), "h": f"people/{slug(person['@id'])}.html"})

for project in json.loads((ROOT / "projects" / "projects.json").read_text())["projects"]:
    if not project.get("pulse"):
        continue  # only the projects Marin Pulse has a page for
    owner = org_name.get(project.get("owner"), "")
    entries.append({"k": "Project", "n": project["name"], "a": [], "c": "", "w": f"Project of {owner}" if owner else "Project", "h": f"projects/{project['id']}.html"})

for event in graph("events"):
    entries.append({"k": "Event", "n": event["name"], "a": sorted(event.get("alternateName", [])), "c": "", "w": "Event", "h": f"events/{slug(event['@id'])}.html"})

# The kinds in the order a search box shows them. The plural is the group heading; where organizations/place-kinds.json
# has the kind (person, service, project, event) its plural comes from there.
place_kinds = {k["key"]: k for k in json.loads((ROOT / "organizations" / "place-kinds.json").read_text())["kinds"]}
KINDS = [("Organization", "Organizations"), ("Program", "Programs"), ("Place", "Places"), ("Service", place_kinds["service"]["plural"]),
         ("Person", place_kinds["person"]["plural"]), ("Project", place_kinds["project"]["plural"]), ("Event", place_kinds["event"]["plural"])]
errors = [f"{e['k']} {e['n']!r}: is not one of the kinds" for e in entries if e["k"] not in dict(KINDS)]
errors += [f"{e['k']} {e['n']!r}: needs a page to open" for e in entries if not e["h"]]
errors += [f"{e['k']} {e['n']!r}: needs a name" for e in entries if not e["n"].strip()]
if errors:
    sys.exit("\n".join(errors))
entries.sort(key=lambda e: (e["k"], e["n"].casefold()))
for e in entries:  # empty fields are left out: the file stays small
    for key in ("a", "c", "w", "d"):
        if not e.get(key) or (key == "w" and e["w"] == e["k"]):
            e.pop(key, None)
doc = {
    "schemaVersion": "1.0.0",
    "title": "What a person can look up in County of Marin data: one list for a search box",
    "generated": "Generated by build_search_index.py from output/, projects/projects.json and organizations/locations.json. Do not edit.",
    "base": BASE,
    "kinds": [{"k": k, "plural": plural} for k, plural in KINDS],
    "entries": entries,
}
text = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
if "--check" in sys.argv:
    if not OUT.exists() or OUT.read_text() != text:
        sys.exit("organizations/search-index.json is out of date. Run: python3 build_search_index.py")
    print(f"ok: organizations/search-index.json is current ({len(entries)} entries)")
else:
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(entries)} entries, {len(text) // 1024} KB")
