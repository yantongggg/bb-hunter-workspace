"""Make workspace hunter skills discoverable from any Grok working directory."""
from __future__ import annotations

import argparse
import json
import os
import time
import re
try:
    import tomllib
except ModuleNotFoundError:  # macOS system Python 3.9
    import tomli as tomllib
from pathlib import Path
from typing import Any


def workspace_skill_dirs(workspace: str | Path) -> list[Path]:
    root = Path(workspace) / ".agents" / "skills"
    if not root.is_dir():
        return []
    return sorted(path for path in root.iterdir() if path.is_dir() and (path / "SKILL.md").is_file())


def agents_skills_path(workspace: str | Path) -> Path:
    return (Path(workspace) / ".agents" / "skills").resolve()


def _link_dir(src: Path, dest: Path, relative: bool = False) -> dict[str, Any]:
    src = src.resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink():
        if dest.resolve() == src:
            return {"name": dest.name, "status": "ok", "path": str(dest)}
        dest.unlink()
    elif dest.exists():
        return {"name": dest.name, "status": "skip-exists", "path": str(dest)}
    target: Path | str = Path(os.path.relpath(src, dest.parent)) if relative else src
    dest.symlink_to(target)
    return {"name": dest.name, "status": "linked", "path": str(dest)}


def link_user_skills(workspace: str | Path, dest: str | Path) -> list[dict[str, Any]]:
    dest_root = Path(dest)
    dest_root.mkdir(parents=True, exist_ok=True)
    return [_link_dir(src, dest_root / src.name) for src in workspace_skill_dirs(workspace)]


def link_project_grok_skills(workspace: str | Path) -> list[dict[str, Any]]:
    workspace = Path(workspace)
    dest_parent = workspace / ".grok" / "skills"
    dest_parent.mkdir(parents=True, exist_ok=True)
    return [_link_dir(src, dest_parent / src.name, relative=True) for src in workspace_skill_dirs(workspace)]


def ensure_config_paths(cfg: str | Path, workspace: str | Path) -> bool:
    path = Path(cfg)
    needle = str(agents_skills_path(workspace))
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    parsed = tomllib.loads(text)
    paths = parsed.get("skills", {}).get("paths", [])
    if not isinstance(paths, list) or any(not isinstance(item, str) for item in paths):
        raise ValueError("[skills].paths must be an array of strings")
    if needle in paths:
        return False
    updated = paths + [needle]
    value = "paths = " + json.dumps(updated) + "\n"
    section = re.search(r"(?m)^\[skills\][ \t]*(?:#.*)?$", text)
    if section:
        end = re.search(r"(?m)^\[", text[section.end():])
        stop = section.end() + end.start() if end else len(text)
        body = text[section.end():stop]
        existing = re.search(r"(?m)^paths[ \t]*=", body)
        if existing:
            cursor = existing.end()
            while cursor < len(body) and body[cursor].isspace():
                cursor += 1
            if cursor >= len(body) or body[cursor] != "[":
                raise ValueError("[skills].paths must be an array")
            depth, quoted, escaped = 0, False, False
            end_value = None
            for pos in range(cursor, len(body)):
                char = body[pos]
                if escaped:
                    escaped = False
                elif char == "\\" and quoted:
                    escaped = True
                elif char == '"':
                    quoted = not quoted
                elif not quoted:
                    if char == "[":
                        depth += 1
                    elif char == "]":
                        depth -= 1
                        if depth == 0:
                            end_value = pos + 1
                            break
            if end_value is None:
                raise ValueError("Unterminated [skills].paths array")
            end_line = body.find("\n", end_value)
            end_line = len(body) if end_line < 0 else end_line + 1
            body = body[:existing.start()] + value + body[end_line:]
        else:
            body = "\n" + value + body.lstrip("\n")
        result = text[:section.end()] + body + text[stop:]
    else:
        result = text.rstrip("\n") + "\n\n[skills]\n" + value
    tomllib.loads(result)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(result, encoding="utf-8")
    return True


def ensure_trusted_folders(path: str | Path, folders: list[str]) -> bool:
    dest = Path(path)
    text = dest.read_text(encoding="utf-8") if dest.is_file() else ""
    changed = False
    now = int(time.time())
    for folder in folders:
        key = f'folders."{folder}"'
        if key in text:
            continue
        block = f"\n[{key}]\ntrusted = true\ndecided_at = {now}\n"
        if text and not text.endswith("\n"):
            text += "\n"
        text += block
        changed = True
    if changed:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
    return changed


def apply(workspace: str | Path, grok_home: str | Path) -> dict[str, Any]:
    workspace = Path(workspace).resolve()
    grok_home = Path(grok_home).resolve()
    return {
        "user_links": link_user_skills(workspace, grok_home / "skills"),
        "project_links": link_project_grok_skills(workspace),
        "config": ensure_config_paths(grok_home / "config.toml", workspace),
        "trusted": ensure_trusted_folders(
            grok_home / "trusted_folders.toml",
            [str(workspace), str(workspace.parent)],
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Link BB hunter skills into Grok user and project skill roots")
    parser.add_argument("--workspace", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--grok-home", default=str(Path.home() / ".grok"))
    args = parser.parse_args()
    print(json.dumps(apply(Path(args.workspace), Path(args.grok_home)), indent=2))


if __name__ == "__main__":
    main()
