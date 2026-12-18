#!/usr/bin/env python3
"""Check every Wrapped file in wrapped/ against schemas/wrapped.schema.json and the rules the schema cannot say.

  python3 check_wrapped.py              check wrapped/
  python3 check_wrapped.py <folder>     check another folder of Wrapped files (used by the tests)

Fails on a missing or unknown field, a value not on its list, a duplicate slide id, a metric count that does not
fit the slide type, a field on the wrong type of slide, a summary that names a slide without numbers, a subject that
is not an organization or program here, a link that is not https://, any < or > in text, and a file name or year
that does not match the id.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
schema = json.loads((ROOT / "schemas" / "wrapped.schema.json").read_text())
FILE, SLIDE, METRIC, SOURCE = schema, schema["$defs"]["slide"], schema["$defs"]["metric"], schema["$defs"]["source"]
METRICS = {"intro": 0, "metric": 1, "comparison": 2, "summary": 0}
ONLY = {"text": "intro", "layout": "comparison", "summary": "comparison", "highlightSlideIds": "summary"}
SUBJECTS = {n["@id"] for f in ("organizations.jsonld", "programs.jsonld") for n in json.loads((ROOT / "output" / f).read_text())["@graph"]}


def fields(where, obj, part, errors):
    """Required and unknown fields, consts, lists of allowed values and patterns, from one part of the schema."""
    if not isinstance(obj, dict):
        errors.append(f"{where}: must be an object")
        return False
    for k in part["required"]:
        if k not in obj or obj[k] in ("", []):
            errors.append(f"{where}: missing {k}")
    for k, v in obj.items():
        rule = part["properties"].get(k)
        if rule is None:
            errors.append(f"{where}: unknown field {k}")
        elif "const" in rule and v != rule["const"]:
            errors.append(f"{where}: {k} must be {json.dumps(rule['const'])}")
        elif "enum" in rule and v not in rule["enum"]:
            errors.append(f"{where}: {k} {v!r} is not one of {', '.join(rule['enum'])}")
        elif "pattern" in rule and isinstance(v, str) and not re.search(rule["pattern"], v):
            errors.append(f"{where}: {k} {v!r} does not match {rule['pattern']}")
    return True


def text_values(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from text_values(v)
    elif isinstance(value, list):
        for v in value:
            yield from text_values(v)


def check(path, errors):
    name = path.name
    try:
        w = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        errors.append(f"{name}: not valid JSON ({e})")
        return
    if not fields(name, w, FILE, errors):
        return
    i = w.get("id", "")
    if f"{i}.json" != name:
        errors.append(f"{name}: the file name must be its id, {i}.json")
    if isinstance(w.get("year"), int) and not str(i).endswith(f"-{w['year']}"):
        errors.append(f"{name}: id {i} must end with its year, {w['year']}")
    if w.get("subject") and w["subject"] not in SUBJECTS:
        errors.append(f"{name}: subject {w['subject']} is not an organization or program in output/")
    if fields(f"{name}: source", w.get("source", {}), SOURCE, errors):
        url = w.get("source", {}).get("url")
        if url is not None and not str(url).startswith("https://"):
            errors.append(f"{name}: source url must start with https://")
    for s in [x for x in text_values(w) if "<" in x or ">" in x]:
        errors.append(f"{name}: no < or > in text (no HTML): {s!r}")

    slides, ids = w.get("slides") or [], set()
    by_id = {s.get("id"): s for s in slides if isinstance(s, dict)}
    for n, s in enumerate(slides, 1):
        where = f"{name}: slide {s.get('id', n) if isinstance(s, dict) else n}"
        if not fields(where, s, SLIDE, errors):
            continue
        sid, kind = s.get("id"), s.get("type")
        if sid in ids:
            errors.append(f"{where}: id is used twice")
        ids.add(sid)
        if kind not in METRICS:
            continue
        if kind != "summary" and not s.get("icon"):
            errors.append(f"{where}: missing icon")
        for k, only in ONLY.items():
            if k in s and kind != only:
                errors.append(f"{where}: {k} is for {only} slides only")
        if len(s.get("metrics", [])) != METRICS[kind]:
            errors.append(f"{where}: a {kind} slide has {METRICS[kind]} metric(s), not {len(s.get('metrics', []))}")
        for m in s.get("metrics", []) + ([s["summary"]] if "summary" in s else []):
            fields(f"{where}: metric", m, METRIC, errors)
        if "mark" in s and not str(s.get("headline", "")).endswith(s["mark"]):
            errors.append(f"{where}: mark {s['mark']!r} must be the end of the headline")
        if "mark" in s and "markAll" in s:
            errors.append(f"{where}: give mark or markAll, not both")
        if kind == "summary":
            for h in s.get("highlightSlideIds", []):
                if by_id.get(h, {}).get("type") not in ("metric", "comparison"):
                    errors.append(f"{where}: highlightSlideIds names {h}, which is not a metric or comparison slide here")


folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "wrapped"
files = sorted(folder.glob("*.json"))
errors = []
for f in files:
    check(f, errors)
print("\n".join(errors) if errors else f"ok: {len(files)} Wrapped file(s)")
sys.exit(1 if errors else 0)
