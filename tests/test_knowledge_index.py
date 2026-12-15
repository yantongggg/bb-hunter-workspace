import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_knowledge_index import KB, render, render_learning


class KnowledgeIndexTests(unittest.TestCase):
    def test_committed_index_and_source_links(self):
        index = render(KB)
        self.assertEqual((KB / "INDEX.md").read_text(encoding="utf-8"), index)
        for source in (KB / "layer1-sources").glob("*.json"):
            self.assertEqual(index.count(f"]({source.relative_to(KB).as_posix()})"), 1)

    def test_reference_gains_one_source_and_keeps_scope(self):
        with tempfile.TemporaryDirectory() as root:
            kb = Path(root)
            code = "CVE-" + "2099-0001"
            refs = dict(main=[], other_branches_only=[code], branch_count=2, snapshot="2099-01-01")
            (kb / "references.json").write_text(json.dumps(refs))
            sources = kb / "layer1-sources"
            sources.mkdir()
            self.assertIn("1 reference only", render(kb))
            row = dict(schema="bbintel.source.v1", layer=1, id="SRC-THN-" + code,
                       cve_id=code, product="A|B", published="2099-01-01", mention_type="background")
            (sources / (row["id"] + ".json")).write_text(json.dumps(row))
            index = render(kb)
            self.assertEqual(index.count(f"[{code}]"), 1)
            self.assertIn(r"Background | A\|B", index)
            self.assertIn(" | other branches |", index)
            self.assertIn("0 reference only", index)
            row["id"] = "SRC-DUPLICATE"
            (sources / "SRC-DUPLICATE.json").write_text(json.dumps(row))
            with self.assertRaisesRegex(ValueError, "repeated CVE"):
                render(kb)

    def test_learning_page_matches_every_index_link(self):
        page = render_learning(KB)
        self.assertEqual((KB / "LEARNING.md").read_text(encoding="utf-8"), page)
        index = render(KB)
        headings = [s[3:].lower() for s in page.splitlines() if s.startswith("## CVE-")]
        self.assertEqual(index.count("](LEARNING.md#cve-"), len(headings))
        for anchor in headings:
            self.assertEqual(index.count(f"](LEARNING.md#{anchor})"), 1)

    def test_new_reference_needs_explicit_learning_state(self):
        with tempfile.TemporaryDirectory() as root:
            kb = Path(root)
            code = "CVE-" + "2099-9999"
            (kb / "layer1-sources").mkdir()
            (kb / "references.json").write_text(json.dumps(dict(main=[code], other_branches_only=[])))
            path = kb / "learning.json"
            path.write_text("[]")
            with self.assertRaisesRegex(ValueError, "Missing learning records"):
                render_learning(kb)
            row = dict(cve_id=code, learning_status="pending", checked_on="2099-01-01",
                       reason="Waiting for a public record")
            path.write_text(json.dumps([row]))
            self.assertIn(row["reason"], render_learning(kb))
            path.write_text(json.dumps([row, row]))
            with self.assertRaisesRegex(ValueError, "Duplicate or unknown"):
                render_learning(kb)
            row["learning_status"] = "verified"
            path.write_text(json.dumps([row]))
            with self.assertRaisesRegex(ValueError, "Unexpected learning status"):
                render_learning(kb)
