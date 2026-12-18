#!/usr/bin/env python3
"""Tests for check_wrapped.py: the real file passes, and each kind of mistake fails with its own message."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
GOOD = json.loads((HERE / "wrapped" / "legislative-affairs-2026.json").read_text())


def run(doc, name=None):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / (name or f"{doc['id']}.json")).write_text(json.dumps(doc))
        r = subprocess.run([sys.executable, str(HERE / "check_wrapped.py"), tmp], capture_output=True, text=True)
        return r.returncode, r.stdout


def slide(doc, sid):
    return next(s for s in doc["slides"] if s["id"] == sid)


class CheckWrappedTests(unittest.TestCase):
    def fails(self, change, message, name=None):
        doc = copy.deepcopy(GOOD)
        change(doc)
        code, out = run(doc, name)
        self.assertEqual(code, 1, out)
        self.assertIn(message, out)

    def test_real_file_passes(self):
        self.assertEqual(run(GOOD), (0, "ok: 1 Wrapped file(s)\n"))

    def test_missing_field(self):
        self.fails(lambda d: d.pop("closing"), "missing closing")

    def test_unknown_field(self):
        self.fails(lambda d: slide(d, "meetings").update(color="#fff"), "unknown field color")

    def test_unknown_theme(self):
        self.fails(lambda d: slide(d, "meetings").update(theme="purple"), "theme 'purple' is not one of")

    def test_unknown_icon(self):
        self.fails(lambda d: slide(d, "meetings").update(icon="rocket"), "icon 'rocket' is not one of")

    def test_duplicate_slide(self):
        self.fails(lambda d: slide(d, "meetings").update(id="earmarks"), "id is used twice")

    def test_metric_count(self):
        self.fails(lambda d: slide(d, "bills")["metrics"].pop(), "a comparison slide has 2 metric(s), not 1")

    def test_field_on_wrong_slide(self):
        self.fails(lambda d: slide(d, "meetings").update(layout="lead"), "layout is for comparison slides only")

    def test_summary_names_intro(self):
        self.fails(lambda d: slide(d, "summary")["highlightSlideIds"].append("intro"), "names intro, which is not a metric")

    def test_unknown_subject(self):
        self.fails(lambda d: d.update(subject=d["subject"] + "-x"), "is not an organization or program")

    def test_link_not_https(self):
        self.fails(lambda d: d["source"].update(url="http://example.org"), "does not match ^https://")

    def test_html_in_text(self):
        self.fails(lambda d: slide(d, "meetings").update(headline="<b>Full</b>"), "no < or > in text")

    def test_mark_not_at_end(self):
        self.fails(lambda d: slide(d, "intro").update(mark="Legislative"), "must be the end of the headline")

    def test_file_name(self):
        self.fails(lambda d: None, "the file name must be its id", name="other-2026.json")

    def test_year(self):
        self.fails(lambda d: d.update(year=2025), "must end with its year, 2025")


if __name__ == "__main__":
    unittest.main()
