#!/usr/bin/env bash
# Checks the data and that every generated file is current. Needs only Python 3.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"
command -v python3 >/dev/null 2>&1 || { printf 'ERROR: Python 3 is required.\n' >&2; exit 1; }

bash -n scripts/check.sh
bash -n scripts/build.sh
bash -n scripts/lock.sh
bash -n scripts/data_sync.sh
python3 -m py_compile check_sources.py check_orgs.py check_consumers.py check_copies.py check_brand.py check_projects.py check_engage.py check_wrapped.py check_schemagov.py copies.py sources_lib.py scripts/sync_consumer.py scripts/sync_copies.py \
  build_sources.py build_org_links.py build_place_links.py build_event_links.py build_place_aliases.py build_facility_list.py build_location_list.py build_person_links.py build_service_links.py build_topic_links.py check_locations.py check_codes.py check_search_hints.py place_lib.py build_org_aliases.py build_org_index.py build_search_index.py extract_pmr.py extract_acs.py build_statistics.py check_statistics.py \
  id_base.py ids_lib.py check_ids.py scripts/move-ids.py

python3 check_ids.py                # data IDs come from id-base.json; no retired ID address anywhere
python3 check_sources.py            # source registry: fields, ids, hashes of stored files
python3 build_sources.py --check    # output/sources.json is current
python3 check_orgs.py               # agencies list and organizations.jsonld agree
python3 build_org_links.py --check  # organizations/monitors.json is current
python3 build_place_links.py --check # organizations/places.json is current
python3 build_event_links.py --check # organizations/events.json is current
python3 build_facility_list.py --check # organizations/facilities.json is current
python3 build_location_list.py --check # organizations/locations.json is current
python3 build_person_links.py --check # organizations/people.json is current
python3 build_service_links.py --check # organizations/services.json is current
python3 build_topic_links.py --check # organizations/topics.json is current
python3 build_place_aliases.py --check # organizations/place-aliases.json is current
python3 build_org_aliases.py --check # organizations/aliases.json is current
python3 build_org_index.py --check   # organizations/index.json is current
python3 build_search_index.py --check   # organizations/search-index.json is current
python3 build_statistics.py --check  # the statistics are current with the stored ACS source
python3 check_statistics.py         # the statistics agree with the mapping, the source and the places
python3 tests/test_statistics.py -q 2>&1 | tail -1   # the ACS margin of error calculations
python3 check_search_hints.py       # the search hints agree with the names
python3 check_codes.py              # every place, facility, event and person has its own code
python3 tests/test_sync_copies.py -q 2>&1 | tail -1   # the shared sync script
python3 check_consumers.py          # every file a consumer copies exists
python3 check_brand.py              # brand.json files and their assets agree
python3 check_projects.py           # the shared list of projects is well formed
python3 check_engage.py             # the Engage campaigns name real projects and organizations
python3 check_wrapped.py            # each team's Wrapped file is well formed
python3 tests/test_wrapped.py -q 2>&1 | tail -1   # the Wrapped check catches each kind of mistake
# The MarinOS Tech, Lighthouse and Updates scripts, without the network. Their weekly results are on the data branch.
for script in scripts/marinos/*.js; do node --check "$script"; done
node scripts/marinos/test-lighthouse.js
node scripts/marinos/test-scan-health.js
node scripts/marinos/test-updates.js
# The results themselves, when a copy is here (bash scripts/get-data.sh) and marin-os, which owns the catalog, is next to this repo.
if [[ -d "$ROOT/data" && -f "$ROOT/../marin-os/catalog.json" ]]; then
  node scripts/marinos/check-tech.js
  node scripts/marinos/check-lighthouse.js
fi
# Outside code must be on the approved list (marin-digital-standards/security/dependencies.md). GitHub runs this on every pull request too.
if [[ -f "$ROOT/../marin-app-shell/scripts/audit-dependencies.py" && -f "$ROOT/../marin-digital-standards/security/approved-dependencies.json" ]]; then
  python3 "$ROOT/../marin-app-shell/scripts/audit-dependencies.py" "$ROOT" --fail
else
  printf 'SKIP: marin-app-shell and marin-digital-standards are not next to this repo; outside code was not checked.\n' >&2
fi
# Nothing permanent about a project may change (ids, Links codes). Compared with main. In GitHub the check
# must run, so a missing main is an error there. On your own machine it is skipped if main has not been fetched.
if git rev-parse --verify --quiet origin/main >/dev/null 2>&1; then
  python3 check_projects.py --against origin/main
  python3 check_locations.py --against origin/main
elif [[ -n "${CI:-}" ]]; then
  printf 'ERROR: origin/main is not fetched, so the projects guard cannot run. Run: git fetch origin main\n' >&2; exit 1
else
  printf 'SKIP: origin/main is not fetched here, so the check for removed projects and changed Links codes was not run.\n' >&2
fi
printf 'Requested checks completed successfully.\n'
