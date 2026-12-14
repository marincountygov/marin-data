#!/usr/bin/env node
// Saves each MarinOS repository's recent updates (its merged pull requests) to data/updates/<repo>.json, so the shell's
// Updates section reads them from the data address and no visitor's browser calls GitHub.
//
// Repositories: every public, non-archived marincountygov repository whose name starts with "marin-", from one list
// request, so a new app is picked up with no list to keep here. Then one request per repository, one at a time.
// Uses the built-in GITHUB_TOKEN on GitHub; it is only ever sent to api.github.com and never printed or written.
//
// A repository that cannot be read keeps its last saved file; the script ends with an error so the run shows red.
// A rate limit (429, or 403 with no requests left) stops the run at once, with no retry.
//
//   node scripts/marinos/updates.js              every repository
//   node scripts/marinos/updates.js --repo NAME  one repository
//   node scripts/marinos/updates.js --dry-run    read the list and the first repository; write nothing

const fs = require("fs");
const path = require("path");
const { updatesDir } = require("./paths");

const API = "https://api.github.com";
const ORG = "marincountygov";
// The shell shows at most this many, newest first. Its Updates code reads the same fields.
const UPDATES_MAX = 100;
const REQUEST_TIMEOUT_MS = 30000;
const RETRY_DELAYS_MS = [5000, 15000];
const PAUSE_MS = 1000;

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const token = () => process.env.GITHUB_TOKEN || process.env.GH_TOKEN || "";

class RateLimited extends Error {}

async function githubJson(apiPath) {
  const headers = { Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "marinos-updates" };
  if (token()) headers.Authorization = `Bearer ${token()}`;
  let message = "";
  for (let attempt = 0; attempt <= RETRY_DELAYS_MS.length; attempt++) {
    try {
      const response = await fetch(`${API}${apiPath}`, { headers, signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS) });
      if (response.ok) return await response.json();
      if (response.status === 429 || (response.status === 403 && response.headers.get("x-ratelimit-remaining") === "0")) {
        throw new RateLimited(`GitHub API rate limit reached at ${apiPath}. Stopped, with no retry.`);
      }
      message = `GitHub API returned ${response.status} for ${apiPath}`;
      if (response.status < 500) throw new Error(message);
    } catch (error) {
      if (error instanceof RateLimited || error.message === message) throw error;
      message = `Request failed for ${apiPath}: ${error.message}`;
    }
    if (attempt < RETRY_DELAYS_MS.length) await sleep(RETRY_DELAYS_MS[attempt]);
  }
  throw new Error(message);
}

/** The repositories that get an updates file, by name, A to Z. */
function updateRepos(repos) {
  return (Array.isArray(repos) ? repos : [])
    .filter((repo) => repo && !repo.private && !repo.archived && /^marin-/.test(repo.name))
    .map((repo) => repo.name)
    .sort();
}

/**
 * The saved updates: pull requests merged into the default branch, newest first, at most UPDATES_MAX. Only the fields
 * the shell reads are kept. The shell turns the title and body into the card's words.
 */
function pickUpdates(pulls) {
  return (Array.isArray(pulls) ? pulls : [])
    .filter((pull) => pull?.merged_at && (!pull.base?.repo?.default_branch || pull.base.ref === pull.base.repo.default_branch))
    .sort((a, b) => Date.parse(b.merged_at) - Date.parse(a.merged_at))
    .slice(0, UPDATES_MAX)
    .map((pull) => ({
      number: pull.number,
      title: String(pull.title ?? ""),
      body: String(pull.body ?? ""),
      mergedAt: pull.merged_at,
      url: pull.html_url,
    }));
}

/** Throws when a saved file is not what the shell expects. */
function checkFile(file) {
  if (!file || typeof file !== "object") throw new Error("not an object");
  if (!/^marin-[a-z0-9-]+$/.test(file.repo || "")) throw new Error(`bad repo "${file.repo}"`);
  if (Number.isNaN(Date.parse(file.generatedAt))) throw new Error("bad generatedAt");
  if (!Array.isArray(file.updates) || file.updates.length > UPDATES_MAX) throw new Error("bad updates list");
  file.updates.forEach((update, index) => {
    if (!Number.isInteger(update.number)) throw new Error(`update ${index}: bad number`);
    if (typeof update.title !== "string" || typeof update.body !== "string") throw new Error(`update ${index}: bad text`);
    if (Number.isNaN(Date.parse(update.mergedAt))) throw new Error(`update ${index}: bad mergedAt`);
    if (!String(update.url).startsWith(`https://github.com/${ORG}/${file.repo}/pull/`)) throw new Error(`update ${index}: bad url`);
  });
  return file;
}

async function main(argv) {
  const dryRun = argv.includes("--dry-run");
  const only = argv.includes("--repo") ? argv[argv.indexOf("--repo") + 1] : "";
  let repos = updateRepos(await githubJson(`/orgs/${ORG}/repos?type=public&per_page=100`));
  if (only) {
    if (!repos.includes(only)) throw new Error(`${only} is not a public, active marin- repository.`);
    repos = [only];
  }
  if (dryRun) repos = repos.slice(0, 1);
  if (!dryRun) fs.mkdirSync(updatesDir, { recursive: true });

  const failed = [];
  for (const repo of repos) {
    try {
      const pulls = await githubJson(`/repos/${ORG}/${repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100`);
      const file = checkFile({ repo, generatedAt: new Date().toISOString(), updates: pickUpdates(pulls) });
      if (dryRun) console.log(`${repo}: ${file.updates.length} updates (dry run, nothing written)`);
      else {
        fs.writeFileSync(path.join(updatesDir, `${repo}.json`), `${JSON.stringify(file, null, 2)}\n`);
        console.log(`${repo}: ${file.updates.length} updates`);
      }
    } catch (error) {
      if (error instanceof RateLimited) throw error;
      failed.push(repo);
      console.error(`${repo}: ${error.message}. Its last saved file stays.`);
    }
    await sleep(PAUSE_MS);
  }

  // A file for a repository that is no longer listed (archived, renamed or private) is removed, on a full run only.
  if (!dryRun && !only) {
    for (const name of fs.readdirSync(updatesDir)) {
      if (name.endsWith(".json") && !repos.includes(name.slice(0, -5))) {
        fs.rmSync(path.join(updatesDir, name));
        console.log(`${name}: removed, the repository is no longer listed`);
      }
    }
  }
  if (failed.length) throw new Error(`Could not read ${failed.length} of ${repos.length}: ${failed.join(", ")}`);
}

module.exports = { updateRepos, pickUpdates, checkFile, UPDATES_MAX };

if (require.main === module) {
  main(process.argv.slice(2)).catch((error) => {
    console.error(error.message);
    process.exit(1);
  });
}
