import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_knowledge_index import KB, render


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
