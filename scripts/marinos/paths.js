// Where the MarinOS Tech, Lighthouse and Updates scripts read and write.
//
// The inputs, catalog.json and tech-components.json, belong to marin-os, so they are read from a copy of it:
// MARINOS_DIR, or ../marin-os next to this repo. The results go under DATA_DIR, or data/ in this repo. On GitHub that
// folder is a copy of the data branch, which the weekly jobs commit to and publish.yml deploys with main, at
// https://marincountygov.github.io/marin-data/data/. On your machine, scripts/get-data.sh fills it from that branch.
// A path inside tech.json (an SBOM's "path") is relative to the data folder, so it works at that address too.

const fs = require("fs");
const path = require("path");

const repoRoot = path.join(__dirname, "..", "..");
const marinosDir = path.resolve(process.env.MARINOS_DIR || path.join(repoRoot, "..", "marin-os"));
const dataDir = path.resolve(process.env.DATA_DIR || path.join(repoRoot, "data"));

// The catalog's apps, without "unlisted": true entries. Those name sites only for their addresses (MarinOS itself, this
// data site and apps MarinOS does not show), so they get no Tech or Lighthouse entry, as MarinOS hides them everywhere.
function listedCatalog() {
  return JSON.parse(fs.readFileSync(path.join(marinosDir, "catalog.json"), "utf8")).filter((app) => !app.unlisted);
}

module.exports = {
  listedCatalog,
  componentsPath: path.join(marinosDir, "tech-components.json"),
  dataDir,
  techPath: path.join(dataDir, "tech", "tech.json"),
  sbomDir: path.join(dataDir, "tech", "sbom"),
  lighthousePath: path.join(dataDir, "lighthouse", "lighthouse.json"),
  updatesDir: path.join(dataDir, "updates"),
};
