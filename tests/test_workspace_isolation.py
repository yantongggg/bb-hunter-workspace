"""Behavioral contract for redirecting mutable research state."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from bbintel.core import target_dir, use_workspace, workspace_root


class WorkspaceIsolationTests(unittest.TestCase):
    def test_workspace_scope_redirects_paths_and_restores_default(self):
        default = workspace_root()

        with tempfile.TemporaryDirectory() as temporary:
            isolated = Path(temporary).resolve()
            with use_workspace(isolated):
                self.assertEqual(workspace_root(), isolated)
                self.assertEqual(
                    target_dir("lab", "isolated-target"),
                    isolated / "platforms" / "lab" / "isolated-target",
                )

        self.assertEqual(workspace_root(), default)


if __name__ == "__main__":
    unittest.main()
