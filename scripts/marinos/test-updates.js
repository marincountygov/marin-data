#!/usr/bin/env node
// Checks which repositories and pull requests the daily Updates job keeps, without calling GitHub.
const assert = require("assert");
const { updateRepos, pickUpdates, checkFile, UPDATES_MAX } = require("./updates.js");

assert.deepEqual(
  updateRepos([
    { name: "marin-qr" },
    { name: "marin-csv" },
    { name: "marin-old", archived: true },
    { name: "marin-links-server", private: true },
    { name: "prototypes" },
    { name: ".github" },
  ]),
  ["marin-csv", "marin-qr"],
  "public, active marin- repositories, A to Z"
);
assert.deepEqual(updateRepos(null), []);

const base = (ref) => ({ ref, repo: { default_branch: "main" } });
const pull = (number, mergedAt, ref = "main", extra = {}) => ({
  number,
  title: `Pull ${number}`,
  body: "## Updates\n- One",
  merged_at: mergedAt,
  html_url: `https://github.com/marincountygov/marin-qr/pull/${number}`,
  base: base(ref),
  user: { login: "someone" },
  ...extra,
});
const picked = pickUpdates([
  pull(1, "2026-12-01T10:00:00Z"),
  pull(2, null),
  pull(3, "2026-12-03T10:00:00Z", "feature"),
  pull(4, "2026-12-04T10:00:00Z"),
  pull(5, "2026-12-02T10:00:00Z", "main", { body: null }),
]);
assert.deepEqual(picked.map((u) => u.number), [4, 5, 1], "merged into main only, newest first");
assert.deepEqual(Object.keys(picked[0]), ["number", "title", "body", "mergedAt", "url"], "only the fields the shell reads");
assert.equal(picked[1].body, "", "an empty body is saved as empty text");

const many = Array.from({ length: UPDATES_MAX + 5 }, (_, i) => pull(i + 1, new Date(Date.UTC(2026, 0, 1 + i)).toISOString()));
assert.equal(pickUpdates(many).length, UPDATES_MAX, "at most the shell's maximum");

const file = { repo: "marin-qr", generatedAt: "2026-12-14T10:00:00Z", updates: picked };
assert.equal(checkFile(file), file);
assert.throws(() => checkFile({ ...file, repo: "other" }), /bad repo/);
assert.throws(() => checkFile({ ...file, updates: [{ ...picked[0], url: "https://example.com/" }] }), /bad url/);
assert.throws(() => checkFile({ ...file, generatedAt: "soon" }), /bad generatedAt/);
console.log("Updates: PASS");
