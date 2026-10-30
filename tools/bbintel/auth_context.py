"""Private authenticated contexts referenced by actor name, never by secret."""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from typing import Mapping


_ENV_NAME = re.compile(r"[A-Z][A-Z0-9_]{1,79}\Z")
_COOKIE_NAME = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]{1,80}\Z")


@dataclass(frozen=True)
class AuthContext:
    """Resolved private credential material for one authorized identity."""

    actor: str
    kind: str
    secret: str
    cookie_name: str = ""
    environment_name: str = ""

    def headers(self) -> dict[str, str]:
        if self.kind == "bearer":
            return {"Authorization": "Bearer " + self.secret}
        if self.kind == "cookie":
            value = self.secret if not self.cookie_name else f"{self.cookie_name}={self.secret}"
            return {"Cookie": value}
        raise ValueError("Unsupported auth context kind")

    @property
    def credential_group(self) -> str:
        material = (self.kind + "\0" + self.headers()[next(iter(self.headers()))]).encode()
        return "credential-" + hashlib.sha256(material).hexdigest()[:16]

    def public(self) -> dict[str, str]:
        return {"actor": self.actor, "kind": self.kind,
                "credential_group": self.credential_group}


class AuthContextStore:
    """Resolve configured actor references while keeping credentials private."""

    def __init__(self, contexts: dict[str, AuthContext]):
        if len(contexts) < 2:
            raise ValueError("At least two authorized identities are required")
        groups = [context.credential_group for context in contexts.values()]
        if len(groups) != len(set(groups)):
            raise ValueError("Authorized identities must use distinct credentials")
        self._contexts = contexts

    @classmethod
    def from_config(cls, config: dict, environ: Mapping[str, str] | None = None) -> "AuthContextStore":
        environ = os.environ if environ is None else environ
        actors = config.get("actors") or {}
        if not isinstance(actors, dict):
            raise ValueError("actors must be an object")
        contexts: dict[str, AuthContext] = {}
        for actor, raw in actors.items():
            if not isinstance(actor, str) or not actor or not isinstance(raw, dict):
                raise ValueError("Invalid actor configuration")
            if actor == "anonymous":
                raise ValueError("Actor name 'anonymous' is reserved for unauthenticated controls")
            spec = raw.get("auth") if isinstance(raw.get("auth"), dict) else raw
            kind = spec.get("kind") or ("bearer" if spec.get("token_env") else "")
            env_name = spec.get("env") or spec.get("token_env") or spec.get("cookie_env")
            if kind not in {"bearer", "cookie"} or not isinstance(env_name, str) or not _ENV_NAME.fullmatch(env_name):
                raise ValueError(f"actors.{actor} has an invalid auth context")
            if env_name not in environ or not isinstance(environ[env_name], str) or not environ[env_name]:
                raise ValueError("Missing environment variable: " + env_name)
            cookie_name = str(spec.get("cookie_name") or "")
            if kind == "cookie" and cookie_name and not _COOKIE_NAME.fullmatch(cookie_name):
                raise ValueError("Invalid cookie name")
            contexts[actor] = AuthContext(actor, kind, environ[env_name], cookie_name, env_name)
        return cls(contexts)

    def actors(self) -> list[str]:
        return sorted(self._contexts)

    def headers_for(self, actor: str) -> dict[str, str]:
        if actor == "anonymous":
            return {}
        if actor not in self._contexts:
            raise ValueError("Unknown identity reference")
        return self._contexts[actor].headers()

    def group_for(self, actor: str) -> str:
        if actor == "anonymous":
            return ""
        if actor not in self._contexts:
            raise ValueError("Unknown identity reference")
        return self._contexts[actor].credential_group

    def public_context(self) -> list[dict[str, str]]:
        return [self._contexts[actor].public() for actor in self.actors()]

    def credential_environment_names(self) -> set[str]:
        """Return credential variable names for child-process environment isolation."""
        return {context.environment_name for context in self._contexts.values()}

    def credential_values(self) -> set[str]:
        """Return credential values so aliases can also be excluded from child processes."""
        return {context.secret for context in self._contexts.values()}

    def contains_secret(self, value: str) -> bool:
        return any(context.secret in value for context in self._contexts.values())
