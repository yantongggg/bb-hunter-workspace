"""Research memory: observations, runs, and hypotheses as searchable records."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import SCHEMA_MEMORY
from .core import ensure_research_layout, overlap_score, read_json, research_dir, target_dir, utc_now, write_json
from .hypothesis import list_hypotheses


def memory_path(platform: str, target: str) -> Path:
    return ensure_research_layout(research_dir(platform, target)) / "memory.json"


def load_memory(platform: str, target: str) -> dict[str, Any]:
    path = memory_path(platform, target)
    if not path.is_file():
        return {"schema": SCHEMA_MEMORY, "platform": platform, "target": target, "updated_utc": utc_now(), "entries": []}
    return read_json(path)


def rebuild_memory(platform: str, target: str) -> dict[str, Any]:
    directory = target_dir(platform, target)
    entries: list[dict[str, Any]] = []
    for hyp in list_hypotheses(platform, target):
        entries.append(
            {
                "kind": "hypothesis",
                "id": hyp.get("id"),
                "status": hyp.get("status"),
                "summary": hyp.get("title") or "",
                "tags": [hyp.get("category") or "", hyp.get("delta") or "", hyp.get("object_type") or ""],
                "utc": hyp.get("updated_utc") or "",
            }
        )
        for obs in hyp.get("observations") or []:
            entries.append(
                {
                    "kind": "observation",
                    "id": hyp.get("id"),
                    "status": hyp.get("status"),
                    "summary": obs.get("summary") or obs.get("actual") or "",
                    "tags": [hyp.get("delta") or "", obs.get("case_id") or ""],
                    "utc": obs.get("utc") or "",
                }
            )
    runs = directory / "runs"
    if runs.is_dir():
        for summary in sorted(runs.glob("*/summary.md")):
            text = summary.read_text(encoding="utf-8", errors="replace")[:2000]
            entries.append(
                {
                    "kind": "run",
                    "id": summary.parent.name,
                    "status": "recorded",
                    "summary": text.splitlines()[0] if text else summary.parent.name,
                    "tags": ["run"],
                    "utc": summary.parent.name,
                    "path": str(summary.relative_to(directory)),
                }
            )
    memory = {
        "schema": SCHEMA_MEMORY,
        "platform": platform,
        "target": target,
        "updated_utc": utc_now(),
        "entries": entries,
        "note": "Memory is a search index of local research records. It is not ground truth.",
    }
    write_json(memory_path(platform, target), memory)
    return memory


def search_memory(platform: str, target: str, query: str, limit: int = 12) -> list[dict[str, Any]]:
    memory = load_memory(platform, target)
    if not memory.get("entries"):
        memory = rebuild_memory(platform, target)
    scored = []
    for entry in memory.get("entries") or []:
        blob = " ".join([entry.get("kind", ""), entry.get("id", ""), entry.get("summary", ""), " ".join(entry.get("tags") or [])])
        score = overlap_score(query, blob)
        if score:
            item = dict(entry)
            item["score"] = round(score, 4)
            scored.append(item)
    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:limit]
