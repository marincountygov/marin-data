# MarinOS data

This branch holds files that jobs write, not people. Nothing here is reviewed, so nothing here is code.

- `data/tech/tech.json` and `data/tech/sbom/`: each app's languages, dependencies, bundled components and declared AI use. Written every week by the Update tech data workflow on main.
- `data/lighthouse/lighthouse.json`: each app's accessibility and speed scores. Written every week by the Lighthouse accessibility workflow on main.

The publish workflow on main deploys main together with this branch's `data/` folder, at https://marincountygov.github.io/marin-data/data/. The scripts and schemas live on main, in `scripts/marinos/` and `schemas/`.
