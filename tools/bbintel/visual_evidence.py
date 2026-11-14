"""Screenshot and recording evidence. A finding needs at least one verified capture before it can be confirmed."""
from __future__ import annotations

from pathlib import Path
import hashlib
import shutil
import subprocess
from typing import Any

from . import SCHEMA_VISUAL
from .core import next_id, read_json, require_record_id, research_dir, utc_now, write_json

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm"}
MIN_IMAGE_BYTES = 2048
MIN_VIDEO_BYTES = 20 * 1024
MIN_IMAGE_WIDTH, MIN_IMAGE_HEIGHT = 320, 200
MIN_VIDEO_SECONDS = 2.0
MAX_BYTES = 200 * 1024 * 1024


def visual_dir(platform: str, target: str) -> Path:
    return research_dir(platform, target) / "visual"


def _sniff(header: bytes, extension: str) -> str:
    """Return 'image' or 'video' when the magic bytes match the extension, else ''."""
    if extension == ".png" and header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image"
    if extension in {".jpg", ".jpeg"} and header.startswith(b"\xff\xd8\xff"):
        return "image"
    if extension in {".mp4", ".mov"} and header[4:8] == b"ftyp":
        return "video"
    if extension == ".webm" and header.startswith(b"\x1a\x45\xdf\xa3"):
        return "video"
    return ""


def _png_size(header: bytes) -> tuple[int, int]:
    return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")


def _video_seconds(path: Path) -> float | None:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True, text=True, timeout=20, check=False,
        ).stdout.strip()
        return float(out)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def inspect_capture(path: Path) -> dict[str, Any]:
    """Validate a capture file. Raises ValueError with the reason when it is not acceptable evidence."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("Capture must be a regular file")
    extension = path.suffix.lower()
    if extension not in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS:
        raise ValueError("Capture must be png, jpg, mp4, mov or webm")
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ValueError("Capture is larger than 200MB")
    with path.open("rb") as handle:
        header = handle.read(32)
    kind = _sniff(header, extension)
    if not kind:
        raise ValueError("File content does not match its extension")
    info: dict[str, Any] = {"kind": "screenshot" if kind == "image" else "recording", "bytes": size, "extension": extension}
    if kind == "image":
        if size < MIN_IMAGE_BYTES:
            raise ValueError("Screenshot is too small to be real evidence")
        if extension == ".png":
            width, height = _png_size(header)
            if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
                raise ValueError(f"Screenshot is {width}x{height}; minimum is {MIN_IMAGE_WIDTH}x{MIN_IMAGE_HEIGHT}")
            info.update(width=width, height=height)
    else:
        if size < MIN_VIDEO_BYTES:
            raise ValueError("Recording is too small to be real evidence")
        seconds = _video_seconds(path)
        if seconds is not None and seconds < MIN_VIDEO_SECONDS:
            raise ValueError(f"Recording is {seconds:.1f}s; minimum is {MIN_VIDEO_SECONDS:.0f}s")
        info["duration_seconds"] = seconds
    return info


def list_visual(platform: str, target: str, hypothesis_id: str = "") -> list[dict[str, Any]]:
    rows = [read_json(path) for path in sorted(visual_dir(platform, target).glob("V-*.json"))]
    return [row for row in rows if not hypothesis_id or row.get("hypothesis_id") == hypothesis_id]


def add_visual(platform: str, target: str, hypothesis_id: str, source: Path, step: str,
               caption: str = "", redacted_reviewed: bool = False) -> dict[str, Any]:
    """Copy a capture into the target, hash it, and record which reproduction step it shows."""
    require_record_id(hypothesis_id, "H")
    step = (step or "").strip()
    if not step:
        raise ValueError("Each capture must name the reproduction step it shows")
    source = Path(source)
    info = inspect_capture(source)
    directory = visual_dir(platform, target)
    directory.mkdir(parents=True, exist_ok=True)
    ident = next_id([row["id"] for row in list_visual(platform, target)], "V")
    stored = directory / f"{ident}{info['extension']}"
    shutil.copyfile(source, stored)
    record = {
        "schema": SCHEMA_VISUAL,
        "id": ident,
        "platform": platform,
        "target": target,
        "hypothesis_id": hypothesis_id,
        "utc": utc_now(),
        "kind": info["kind"],
        "file": stored.name,
        "sha256": hashlib.sha256(stored.read_bytes()).hexdigest(),
        "bytes": info["bytes"],
        "step": step,
        "caption": caption,
        "redacted_reviewed": bool(redacted_reviewed),
        **{key: info[key] for key in ("width", "height", "duration_seconds") if key in info},
    }
    write_json(directory / f"{ident}.json", record)
    return record


def stored_path(platform: str, target: str, record: dict[str, Any]) -> Path | None:
    name = record.get("file") or ""
    if not name or Path(name).name != name:
        return None
    path = visual_dir(platform, target) / name
    return path if path.is_file() and not path.is_symlink() else None


def verify_visual(platform: str, target: str, hypothesis_id: str) -> dict[str, Any]:
    """Re-check every stored capture against its recorded hash. Tampering or deletion fails the gate."""
    rows = list_visual(platform, target, hypothesis_id)
    problems: list[str] = []
    valid = 0
    for row in rows:
        path = stored_path(platform, target, row)
        if path is None:
            problems.append(f"{row.get('id')}: stored file is missing")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != row.get("sha256"):
            problems.append(f"{row.get('id')}: file no longer matches its recorded hash")
        elif not row.get("redacted_reviewed"):
            problems.append(f"{row.get('id')}: not marked as redacted and reviewed")
        elif not row.get("step"):
            problems.append(f"{row.get('id')}: no reproduction step recorded")
        else:
            valid += 1
    missing = []
    if not rows:
        missing.append("visual_evidence")
    elif valid == 0 or problems:
        missing.append("visual_evidence_verified")
    return {
        "ok": not missing,
        "valid": valid,
        "total": len(rows),
        "screenshots": sum(1 for row in rows if row.get("kind") == "screenshot"),
        "recordings": sum(1 for row in rows if row.get("kind") == "recording"),
        "problems": problems,
        "missing": missing,
    }
