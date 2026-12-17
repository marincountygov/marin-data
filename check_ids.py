#!/usr/bin/env python3
"""Data IDs start with id-base.json's idBase, and code never types it in.

    python3 check_ids.py                    # this repo
    python3 check_ids.py ../marin-os ...    # also other repos: no retired address there either

Fails when:
- a code file here writes the ID address instead of reading it from id-base.json (id_base.py);
- an address in id-base.json's retired list appears in any file, here or in a repo named.
"""
import sys
from pathlib import Path

from ids_lib import CODE, ROOT, SETTING, setting, text_files

ALLOWED_CODE = {ROOT / "id_base.py", ROOT / "check_ids.py", ROOT / "ids_lib.py"}


def problems(repos):
    s = setting()
    base, retired = s["idBase"], s.get("retired", [])
    out = []
    if not (base.startswith("https://") and base.endswith("/id/")):
        out.append(f"id-base.json: idBase must start with https:// and end with /id/ ({base})")
    for repo in [ROOT, *repos]:
        for f, text in text_files(repo):
            if f == SETTING:
                continue
            for old in retired:
                if old in text:
                    out.append(f"{f}: {text.count(old)} IDs still use the retired address {old}")
            if repo == ROOT and f.suffix in CODE and f not in ALLOWED_CODE and "/tests/" not in f.as_posix() and base in text:
                out.append(f"{f}: types the ID address; read ID_BASE from id_base.py")
    return out


def main():
    found = problems([Path(p).resolve() for p in sys.argv[1:]])
    for p in found:
        print(p)
    if found:
        sys.exit(1)
    print("ok: data IDs come from id-base.json")


if __name__ == "__main__":
    main()
