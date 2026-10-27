"""Replaceable planner interface and an installed Codex CLI adapter.

The model proposes an order only. The investigator validates and executes every
request through the existing scoped HTTP transport.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .reasoning import recommend


class CodexPlanner:
    def __init__(self, timeout: int = 120):
        if not shutil.which("codex"):
            raise RuntimeError("Codex CLI is not installed")
        self.timeout = timeout
        self.invocations: list[dict] = []

    def choose(self, options: list[dict], dead_ends: list[dict]) -> dict:
        if not options:
            raise ValueError("No observed options to plan")
        profile = recommend("authorization_analysis", ["conflicting_observations"] if dead_ends else [])
        effort = {"low": "low", "moderate": "medium", "high": "high",
                  "very_high": "high", "maximum": "xhigh"}[profile["effort"]]
        schema = {"type": "object", "properties": {
            "owner": {"type": "string", "enum": ["A", "B"]},
            "reader": {"type": "string", "enum": ["A", "B"]}},
            "required": ["owner", "reader"], "additionalProperties": False}
        prompt = ("Select the next independent actor comparison from the observed options. "
                  "Return only the JSON object. Do not claim a vulnerability.\n" +
                  json.dumps({"options": options, "prior_dead_ends": dead_ends}, ensure_ascii=False))
        with tempfile.TemporaryDirectory(prefix="bb-planner-") as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            output_path = root / "answer.json"
            schema_path.write_text(json.dumps(schema))
            cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check", "--json",
                   "--sandbox", "read-only", "-C", tmp, "-c", f'model_reasoning_effort="{effort}"',
                   "--output-schema", str(schema_path), "--output-last-message", str(output_path), "-"]
            started = time.monotonic()
            try:
                result = subprocess.run(cmd, input=prompt, text=True, capture_output=True,
                                        timeout=self.timeout, check=False)
            except subprocess.TimeoutExpired as exc:
                self.invocations.append({"effort": effort, "seconds": round(time.monotonic() - started, 3),
                                         "status": "timeout"})
                raise RuntimeError("Codex planner timed out") from exc
            metric = {"effort": effort, "seconds": round(time.monotonic() - started, 3),
                      "status": "ok" if result.returncode == 0 else "failed", "exit_code": result.returncode}
            for line in result.stdout.splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
                    metric["usage"] = {key: value for key, value in event["usage"].items()
                                       if isinstance(value, (int, float)) and not isinstance(value, bool)}
            self.invocations.append(metric)
            if result.returncode != 0 or not output_path.is_file():
                raise RuntimeError("Codex planner invocation failed; no experiment was selected")
            try:
                choice = json.loads(output_path.read_text())
            except ValueError as exc:
                raise RuntimeError("Codex planner returned invalid JSON") from exc
        if choice not in options:
            raise ValueError("Planner selected an option outside observed self-owned resources")
        return choice
