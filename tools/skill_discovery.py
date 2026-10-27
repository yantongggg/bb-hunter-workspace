#!/usr/bin/env python3
"""Discover workspace hunter skills and optionally link them for the local CLI."""
from __future__ import annotations

from pathlib import Path
from typing import Any


def workspace_skill_dirs(workspace: str | Path) -> list[Path]:
    root = Path(workspace) / ".agents" / "skills"
    if not root.is_dir():
        return []
    return sorted(path for path in root.iterdir() if path.is_dir() and (path / "SKILL.md").is_file())


def link_user_skills(workspace: str | Path, dest: str | Path) -> list[dict[str, Any]]:
    dest_root = Path(dest)
    dest_root.mkdir(parents=True, exist_ok=True)
    results = []
    for src in workspace_skill_dirs(workspace):
        target = dest_root / src.name
        if target.exists() and not target.is_symlink():
            results.append({"name": src.name, "status": "skip-exists", "path": str(target)})
            continue
        if target.is_symlink() or target.exists():
            target.unlink()
        target.symlink_to(src.resolve(), target_is_directory=True)
        results.append({"name": src.name, "status": "linked", "path": str(target)})
    return results


def ensure_config_paths(cfg: str | Path, workspace: str | Path) -> None:
    path = Path(cfg)
    needle = str((Path(workspace) / ".agents" / "skills").resolve())
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if needle in text:
        return
    addition = "\n[skills]\nworkspace_path = \"" + needle.replace("\\", "\\\\") + "\"\n"
    path.write_text(text + addition, encoding="utf-8")


def ensure_trusted_folders(path: str | Path, folders: list[str]) -> None:
    dest = Path(path)
    text = dest.read_text(encoding="utf-8") if dest.is_file() else ""
    for folder in folders:
        key = f'folders."{folder}"'
        if key in text:
            continue
        text += f'\n[{key}]\ntrusted = true\ndecided_at = 0\n'
    dest.write_text(text, encoding="utf-8")
