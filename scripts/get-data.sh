#!/usr/bin/env bash
# Copies the data branch's data/ folder into data/ here, so pages on your machine show the latest MarinOS Tech,
# Lighthouse and Updates results: the shell reads them from http://localhost:8050/data/ (python3 -m http.server 8050 in this repo).
# data/ is git-ignored on main. The scheduled jobs write the branch; see .github/workflows/update-tech.yml, lighthouse.yml and update-updates.yml.
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch --quiet origin data
rm -rf data
git archive origin/data data | tar -x
echo "Copied the data branch into data/ ($(git log -1 --format='%h, %cs' origin/data))."
