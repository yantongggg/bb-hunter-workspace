"""Purpose-built CTF fixture, inspected and executed locally."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BinaryResearchTests(unittest.TestCase):
    @unittest.skipUnless(all(shutil.which(tool) for tool in ("gcc", "readelf", "nm", "objdump")),
                         "local ELF toolchain unavailable")
    def test_isolated_elf_inspection_and_crash_control(self):
        run = subprocess.run([sys.executable, str(ROOT / "tools/demo_binary_lab.py")],
                             cwd=ROOT, capture_output=True, text=True, timeout=15, check=False)
        self.assertEqual(run.returncode, 0,
                         "binary fixture failed\nstdout:\n" + run.stdout[-2000:] +
                         "\nstderr:\n" + run.stderr[-4000:])
        result = json.loads(run.stdout)
        self.assertTrue(result["function_found"])
        self.assertIn("fgets@plt", result["read_note_calls"])
        self.assertFalse(result["control_crashed"])
        self.assertTrue(result["long_input_crashed"])
        self.assertTrue(result["long_input_asan_observed"])
