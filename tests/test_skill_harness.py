#!/usr/bin/env python3
"""Harness tests for hunter-skill discovery, identity, and UAT persistence."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import identity
import skill_discovery
import uat_matrix

COLLECT_SESSIONS = Path.home() / ".grok" / "bundled" / "skills" / "learn" / "collect_sessions.py"
BB_HUNTER = ROOT / ".agents" / "skills" / "bb-hunter" / "SKILL.md"
UAT_SKILL = ROOT / ".agents" / "skills" / "uat-case-result-md" / "SKILL.md"
USER_SKILLS = Path.home() / ".grok" / "skills"
CONFIG = Path.home() / ".grok" / "config.toml"
TRUSTED = Path.home() / ".grok" / "trusted_folders.toml"
WORKSPACE = ROOT


def load_collect_sessions():
    spec = importlib.util.spec_from_file_location("collect_sessions", COLLECT_SESSIONS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class IdentityTests(unittest.TestCase):
    def test_plus_alias_invented_from_base_mailbox(self):
        self.assertTrue(
            identity.invented_plus_alias(
                "cici@bugcrowdninja.com",
                "cici+ld-a@bugcrowdninja.com",
            )
        )

    def test_exact_mailbox_is_not_invented(self):
        self.assertFalse(
            identity.invented_plus_alias(
                "cici@bugcrowdninja.com",
                "cici@bugcrowdninja.com",
            )
        )

    def test_user_supplied_plus_alias_is_kept(self):
        self.assertFalse(
            identity.invented_plus_alias(
                "cici+ld-a@bugcrowdninja.com",
                "cici+ld-a@bugcrowdninja.com",
            )
        )

    def test_different_local_part_is_not_plus_alias_invention(self):
        self.assertFalse(identity.invented_plus_alias("alice@ex.com", "bob@ex.com"))

    def test_exact_identity_normalizes_case_and_space(self):
        self.assertTrue(identity.exact_identity("Cici@BugcrowdNinja.com ", "cici@bugcrowdninja.com"))
        self.assertFalse(identity.exact_identity("cici@bugcrowdninja.com", "cici+ld-a@bugcrowdninja.com"))


class UatMatrixTests(unittest.TestCase):
    SAMPLE = [
        {
            "id": "AUTHZ-001",
            "actor": "A",
            "object": "profile",
            "operation": "GET",
            "expected": "owner can read own profile",
            "observed": "200",
            "persisted": "unchanged",
            "result": "pass",
        },
        {
            "id": "AUTHZ-002",
            "actor": "B",
            "object": "profile-A",
            "operation": "GET",
            "expected": "403 or 404",
            "observed": "",
            "persisted": "",
            "result": "untested",
        },
        {
            "id": "AUTHZ-003",
            "actor": "B",
            "object": "profile-A",
            "operation": "PATCH",
            "expected": "403",
            "observed": "200 mutated display name",
            "persisted": "display name changed",
            "result": "fail",
        },
    ]

    def test_render_contains_independent_literals(self):
        md = uat_matrix.render(self.SAMPLE)
        self.assertIn("| AUTHZ-001 |", md)
        self.assertIn("| AUTHZ-002 |", md)
        self.assertIn("| untested |", md)
        self.assertIn("ran: 2", md)
        self.assertIn("failed: 1", md)
        self.assertIn("blocked: 0", md)
        self.assertNotIn("pass", md.split("AUTHZ-002")[1].split("\n")[0])

    def test_untested_is_not_pass(self):
        row = uat_matrix.normalize_result({"observed": "", "result": "pass"})
        self.assertEqual(row, "untested")

    def test_write_appends_and_preserves_prior_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "UAT-CASES.md"
            path.write_text("# prior hunt\nkeep me\n", encoding="utf-8")
            uat_matrix.write(path, self.SAMPLE)
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("# prior hunt\nkeep me\n"))
            self.assertIn("| AUTHZ-003 |", text)

    def test_cli_writes_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "cases.json"
            out = Path(tmp) / "UAT-CASES.md"
            src.write_text(json.dumps(self.SAMPLE), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(TOOLS / "uat_matrix.py"), "--out", str(out), "--json", str(src)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0)
            text = out.read_text(encoding="utf-8")
            self.assertIn("| AUTHZ-001 |", text)
            self.assertIn("ran: 2", text)


class CollectorProjectRootsTests(unittest.TestCase):
    def test_desktop_bb_without_git_root_only_scans_cwd_grok_skills(self):
        mod = load_collect_sessions()
        dirs = mod.project_skill_dirs("/Users/a00156501/Desktop/bb", "")
        self.assertEqual(
            dirs,
            [("/Users/a00156501/Desktop/bb/.grok/skills", "/Users/a00156501/Desktop/bb")],
        )

    def test_collector_does_not_scan_agents_skills(self):
        mod = load_collect_sessions()
        dirs = mod.project_skill_dirs(str(WORKSPACE), str(WORKSPACE))
        self.assertEqual([d for d, _ in dirs], [str(WORKSPACE / ".grok" / "skills")])
        self.assertTrue(all(".agents" not in d for d, _ in dirs))


class SkillDiscoveryUnitTests(unittest.TestCase):
    def test_workspace_lists_core_hunters(self):
        names = {p.name for p in skill_discovery.workspace_skill_dirs(WORKSPACE)}
        for required in (
            "bb-hunter",
            "api-authz-hunter",
            "business-logic-hunter",
            "race-state-hunter",
            "false-positive-validator",
            "bb-proof-reporter",
        ):
            self.assertIn(required, names)

    def test_link_into_temp_preserves_existing_real_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skills"
            keep = dest / "desktop-preview"
            keep.mkdir(parents=True)
            (keep / "SKILL.md").write_text("keep", encoding="utf-8")
            skill_discovery.link_user_skills(WORKSPACE, dest)
            hunter = dest / "bb-hunter" / "SKILL.md"
            self.assertTrue(hunter.is_file())
            self.assertEqual(
                hunter.resolve(),
                (WORKSPACE / ".agents" / "skills" / "bb-hunter" / "SKILL.md").resolve(),
            )
            self.assertEqual((keep / "SKILL.md").read_text(encoding="utf-8"), "keep")
            self.assertFalse(keep.is_symlink())

    def test_link_skips_existing_real_skill_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skills"
            keep = dest / "bb-hunter"
            keep.mkdir(parents=True)
            (keep / "SKILL.md").write_text("keep", encoding="utf-8")
            results = skill_discovery.link_user_skills(WORKSPACE, dest)
            self.assertEqual((keep / "SKILL.md").read_text(encoding="utf-8"), "keep")
            skipped = [r["name"] for r in results if r["status"] == "skip-exists"]
            self.assertIn("bb-hunter", skipped)

    def test_ensure_config_paths_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.toml"
            cfg.write_text("[cli]\ninstaller = \"internal\"\n", encoding="utf-8")
            skill_discovery.ensure_config_paths(cfg, WORKSPACE)
            skill_discovery.ensure_config_paths(cfg, WORKSPACE)
            text = cfg.read_text(encoding="utf-8")
            needle = str((WORKSPACE / ".agents" / "skills").resolve())
            self.assertEqual(text.count(needle), 1)
            self.assertIn("[cli]\ninstaller = \"internal\"", text)

    def test_ensure_trusted_folders_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trusted_folders.toml"
            path.write_text(
                '[folders."/Users/a00156501/Desktop/MBB-MAIN"]\ntrusted = true\ndecided_at = 1\n',
                encoding="utf-8",
            )
            skill_discovery.ensure_trusted_folders(path, [str(WORKSPACE)])
            skill_discovery.ensure_trusted_folders(path, [str(WORKSPACE)])
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count(f'folders."{WORKSPACE}"'), 1)
            self.assertIn("MBB-MAIN", text)


class SkillContentTests(unittest.TestCase):
    def test_bb_hunter_legal_hunt_trigger(self):
        text = BB_HUNTER.read_text(encoding="utf-8")
        self.assertIn("哈咯 这个是合法bug bounty", text)
        self.assertIn("合法的bugbounty网站", text)

    def test_bb_hunter_exact_identity_rule(self):
        text = BB_HUNTER.read_text(encoding="utf-8")
        self.assertIn("plus-alias", text)
        self.assertIn("exact researcher email", text)

    def test_bb_hunter_standalone_chrome_rule(self):
        text = BB_HUNTER.read_text(encoding="utf-8")
        self.assertIn("接独立 Chrome", text)
        self.assertIn("chrome-devtools", text)

    def test_uat_skill_records_every_case(self):
        text = UAT_SKILL.read_text(encoding="utf-8")
        self.assertIn("把全部testcase 和 result记录起来", text)
        self.assertIn("UAT-CASES.md", text)
        self.assertIn("untested", text)


class LiveHarnessTests(unittest.TestCase):
    def setUp(self):
        dest = USER_SKILLS / "bb-hunter" / "SKILL.md"
        if not dest.exists():
            self.skipTest("Grok user skill links are not installed in this environment")

    def test_user_skills_symlink_to_workspace_hunters(self):
        src = (WORKSPACE / ".agents" / "skills" / "bb-hunter" / "SKILL.md").resolve()
        dest = (USER_SKILLS / "bb-hunter" / "SKILL.md").resolve()
        self.assertEqual(src, dest)
        logic = (USER_SKILLS / "business-logic-hunter" / "SKILL.md").resolve()
        self.assertEqual(
            (WORKSPACE / ".agents" / "skills" / "business-logic-hunter" / "SKILL.md").resolve(),
            logic,
        )
        uat = (USER_SKILLS / "uat-case-result-md" / "SKILL.md").resolve()
        self.assertEqual(
            (WORKSPACE / ".agents" / "skills" / "uat-case-result-md" / "SKILL.md").resolve(),
            uat,
        )

    def test_desktop_preview_skill_preserved(self):
        preview = USER_SKILLS / "desktop-preview" / "SKILL.md"
        self.assertTrue(preview.is_file())
        self.assertFalse(preview.parent.is_symlink())

    def test_config_lists_workspace_skill_path(self):
        text = CONFIG.read_text(encoding="utf-8")
        self.assertIn(str((WORKSPACE / ".agents" / "skills").resolve()), text)

    def test_workspace_is_trusted(self):
        text = TRUSTED.read_text(encoding="utf-8")
        self.assertIn(str(WORKSPACE), text)

    def test_project_grok_skills_mirror_agents(self):
        project = WORKSPACE / ".grok" / "skills" / "bb-hunter" / "SKILL.md"
        self.assertTrue(project.is_file())
        self.assertEqual(
            project.resolve(),
            (WORKSPACE / ".agents" / "skills" / "bb-hunter" / "SKILL.md").resolve(),
        )


if __name__ == "__main__":
    unittest.main()
