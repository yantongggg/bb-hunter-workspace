#!/usr/bin/env python3
"""Researcher identity helpers. Do not invent plus-aliases."""
from __future__ import annotations


def _split(addr: str) -> tuple[str, str]:
    text = (addr or "").strip().lower()
    if "@" not in text:
        return text, ""
    local, _, domain = text.partition("@")
    return local, domain


def exact_identity(left: str, right: str) -> bool:
    return _split(left) == _split(right) and bool(_split(left)[0])


def invented_plus_alias(base: str, candidate: str) -> bool:
    """True only when candidate adds a +tag to the base mailbox on the same domain."""
    base_local, base_domain = _split(base)
    cand_local, cand_domain = _split(candidate)
    if not base_local or not cand_local or base_domain != cand_domain:
        return False
    if "+" in base_local:
        return False
    if "+" not in cand_local:
        return False
    prefix, _, _tag = cand_local.partition("+")
    return prefix == base_local and candidate.strip().lower() != base.strip().lower()
