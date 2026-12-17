#!/usr/bin/env python3
"""Move every data ID to a new address, once, in one change.

    python3 scripts/move-ids.py https://NEW/id/                         # report what would change here
    python3 scripts/move-ids.py https://NEW/id/ ../marin-os --write     # change this repo and the repos named

IDs are names, not links, so this runs only when the lasting address is agreed. It replaces id-base.json's idBase
with the new address in every text file of this repo and of each repo named (for files kept by hand there, such as
marin-os/projects.json), sets idBase to the new address, and adds the old one to retired, so check_ids.py fails on
any copy left behind. Consumers then take the new copies (scripts/data_sync.sh) and rebuild. No dependencies.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ids_lib import ROOT, SETTING, setting, text_files  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("new", help="the new address IDs start with, ending in /id/")
    ap.add_argument("repos", nargs="*", help="other repos with IDs kept by hand")
    ap.add_argument("--write", action="store_true", help="change the files (otherwise only report)")
    args = ap.parse_args()
    s = setting()
    old, new = s["idBase"], args.new
    if not (new.startswith("https://") and new.endswith("/id/")):
        sys.exit(f"The new address must start with https:// and end with /id/: {new}")
    if new == old or new in s.get("retired", []):
        sys.exit(f"{new} is the current or a retired address; IDs move once, to a new address.")
    total = 0
    for repo in [ROOT, *(Path(r).resolve() for r in args.repos)]:
        files = hits = 0
        for f, text in text_files(repo):
            if f == SETTING or old not in text:
                continue
            n = text.count(old)
            files += 1
            hits += n
            if args.write:
                f.write_text(text.replace(old, new), encoding="utf-8")
        total += hits
        print(f"{repo.name}: {hits} IDs in {files} files")
    if args.write:
        s["idBase"] = new
        s["retired"] = [*s.get("retired", []), old]
        SETTING.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n")
        print(f"moved {total} IDs from {old} to {new}. Next: python3 check_ids.py with the same repos, then sync and rebuild every consumer.")
    else:
        print(f"{total} IDs would move from {old} to {new}. Run again with --write to change them.")


if __name__ == "__main__":
    main()
