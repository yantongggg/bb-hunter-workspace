"""Local CTF ELF inspection and bounded crash observation."""
from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path


def inspect_elf(path: Path) -> dict:
    path = path.resolve(strict=True)
    raw = path.read_bytes()
    if raw[:4] != b"\x7fELF" or len(raw) > 32 * 1024 * 1024:
        raise ValueError("Expected an ELF file no larger than 32 MiB")
    header = subprocess.run(["readelf", "-h", str(path)], capture_output=True, text=True,
                            timeout=10, check=True).stdout
    symbols = subprocess.run(["nm", "--defined-only", str(path)], capture_output=True, text=True,
                             timeout=30, check=False).stdout
    functions = sorted(set(re.findall(r"^[0-9a-fA-F]+ [Tt] (\S+)$", symbols, re.MULTILINE)))
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
            "elf_class": (re.search(r"Class:\s*(\S+)", header) or [None, "unknown"])[1],
            "machine": (re.search(r"Machine:\s*(.+)", header) or [None, "unknown"])[1].strip(),
            "functions": functions, "symbol_status": "available" if functions else "stripped_or_no_symbols"}


def inspect_function(path: Path, name: str) -> dict:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,100}", name):
        raise ValueError("Invalid function name")
    report = inspect_elf(path)
    if name not in report["functions"]:
        raise ValueError("Function is not in the ELF symbol table")
    output = subprocess.run(["objdump", "-d", "--no-show-raw-insn",
                             f"--disassemble={name}", str(path.resolve())],
                            capture_output=True, text=True, timeout=10, check=True).stdout
    calls = sorted(set(re.findall(r"\bcall\w*\s+[^\n]*<([^>]+)>", output)))
    return {"function": name, "binary_sha256": report["sha256"],
            "call_targets": calls, "instruction_lines": sum(bool(re.match(r"\s*[0-9a-f]+:", line))
                                                   for line in output.splitlines())}


def probe_ctf_binary(path: Path, payload: bytes, *, timeout: float = 2) -> dict:
    if len(payload) > 4096 or not 0 < timeout <= 10:
        raise ValueError("Bounded local CTF input and timeout required")
    report = inspect_elf(path)
    try:
        result = subprocess.run([str(path.resolve())], input=payload, capture_output=True,
                                timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return {"binary_sha256": report["sha256"], "input_sha256": hashlib.sha256(payload).hexdigest(),
                "timed_out": True, "crashed": False}
    stderr = result.stderr[:16384]
    return {"binary_sha256": report["sha256"], "input_sha256": hashlib.sha256(payload).hexdigest(),
            "exit_code": result.returncode, "timed_out": False,
            "crashed": result.returncode < 0 or b"AddressSanitizer" in stderr,
            "asan_observed": b"AddressSanitizer" in stderr,
            "stderr_sha256": hashlib.sha256(stderr).hexdigest()}
