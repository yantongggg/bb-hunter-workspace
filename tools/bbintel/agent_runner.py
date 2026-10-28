"""Codex CLI planner returning structured intentions, never executable commands."""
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

    def decide(self, context: dict) -> dict:
        """Select a bounded research experiment from compact observed state."""
        profile = recommend("authorization_analysis", ["conflicting_observations"]
                            if context.get("recent_experiments") else [])
        effort = {"low": "low", "moderate": "medium", "high": "high",
                  "very_high": "high", "maximum": "xhigh"}[profile["effort"]]
        schema = {"type": "object", "properties": {
            "action": {"type": "string", "enum": ["experiment", "stop"]},
            "hypothesis": {"type": "string"}, "reason": {"type": "string"},
            "expected_invariant": {"type": "string"}, "negative_control": {"type": "string"},
            "experiment": {"type": "object", "properties": {
                "endpoint": {"type": "string"}, "method": {"type": "string"},
                "actor": {"type": "string"}, "resource_id": {"type": "string"},
                "params": {"type": "object", "additionalProperties": {"type": "string"}}},
                "required": ["endpoint", "method", "actor", "resource_id", "params"],
                "additionalProperties": False}},
            "required": ["action", "hypothesis", "reason", "expected_invariant",
                         "negative_control", "experiment"], "additionalProperties": False}
        prompt = ("You are researching only self-owned lab resources. Choose one specific next HTTP "
                  "experiment from the declared endpoints and observed IDs, or stop. Interpret the last "
                  "actual observation and revise your hypothesis when contradicted. A 200 is not proof. "
                  "The executor will reject undeclared paths, identities and methods; it will validate "
                  "findings separately. A failed route is evidence to consider other declared routes; "
                  "do not stop after one dead end if untested routes and budget remain. "
                  "Never request shell execution. For stop, fill experiment with "
                  "empty strings and an empty params object. Return JSON only.\n" +
                  json.dumps(context, ensure_ascii=False, separators=(",", ":")))
        return self._invoke(prompt, schema, effort)

    def _invoke(self, prompt: str, schema: dict, effort: str) -> dict:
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
                                         "status": "timeout", "prompt_bytes": len(prompt.encode())})
                raise RuntimeError("Codex planner timed out") from exc
            metric = {"effort": effort, "seconds": round(time.monotonic() - started, 3),
                      "status": "ok" if result.returncode == 0 else "failed", "exit_code": result.returncode,
                      "prompt_bytes": len(prompt.encode()), "tool_calls": 0}
            for line in result.stdout.splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
                    metric["usage"] = {key: value for key, value in event["usage"].items()
                                       if isinstance(value, (int, float)) and not isinstance(value, bool)}
                if event.get("type") == "item.started" and isinstance(event.get("item"), dict) and \
                        event["item"].get("type") in ("command_execution", "mcp_tool_call", "web_search", "file_change"):
                    metric["tool_calls"] += 1
            if metric["tool_calls"]:
                metric["status"] = "rejected_tool_use"
            self.invocations.append(metric)
            if metric["tool_calls"]:
                raise RuntimeError("Codex planner attempted a tool call; this decision is invalid")
            if result.returncode != 0 or not output_path.is_file():
                raise RuntimeError("Codex planner invocation failed; no experiment was selected")
            try:
                return json.loads(output_path.read_text())
            except ValueError as exc:
                raise RuntimeError("Codex planner returned invalid JSON") from exc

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
        choice = self._invoke(prompt, schema, effort)
        if choice not in options:
            raise ValueError("Planner selected an option outside observed self-owned resources")
        return choice
