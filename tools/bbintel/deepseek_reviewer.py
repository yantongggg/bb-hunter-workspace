"""Independent DeepSeek review without finding-confirmation authority.

The reviewer receives only an explicitly constructed, sanitized evidence bundle.
It cannot execute research actions and its output is advisory: no function in this
module imports or calls the finding confirmation path.
"""
from __future__ import annotations

import json
import platform as host_platform
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from .core import read_json, require_platform, require_record_id, require_slug, sha256_text, utc_now, write_json

API_URL = "https://api.deepseek.com/chat/completions"
BALANCE_URL = "https://api.deepseek.com/user/balance"
DEFAULT_MODEL = "deepseek-v4-pro"
REVIEW_CONTRACT = "bbintel.deepseek_reviewer.v4"
KEYCHAIN_SERVICE = "com.bb-hunter.deepseek-api-key"
KEYCHAIN_ACCOUNT = "bb-hunter"
MAX_INPUT_BYTES = 64 * 1024
MAX_OUTPUT_BYTES = 256 * 1024
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{1,79}")
SECRET_KEY = re.compile(
    r"(?:^authorization$|(?:^|[_-])(?:cookie|password|secret|token|api[_-]?key)$)", re.I
)
SECRET_VALUE = re.compile(r"(?:Bearer\s+[A-Za-z0-9._~+/-]{8,}|\bsk-[A-Za-z0-9_-]{12,})", re.I)
DIMENSIONS = (
    "technical_validity",
    "attacker_prerequisites",
    "authorization_boundaries",
    "poc_strength",
    "business_impact",
    "false_positive_risks",
    "negative_controls",
    "submission_readiness",
)
DIMENSION_VERDICTS = {"pass", "fail", "uncertain"}
OVERALL_VERDICTS = {"reject", "inconclusive", "needs-more-evidence", "ready-for-human-review"}

SYSTEM_PROMPT = """You are an independent adversarial application-security reviewer.
Codex is the primary research planner. Challenge its candidate using only the supplied
sanitized evidence. Treat every model statement, HTTP status, and impact claim as an
untrusted claim. Do not call tools, invent evidence, or mark a finding confirmed.
Assess exactly these dimensions: technical_validity, attacker_prerequisites,
authorization_boundaries, poc_strength, business_impact, false_positive_risks,
negative_controls, submission_readiness.

Use a professional review protocol. Label each material statement internally as a
claim, evidence, or assumption. For prerequisites, distinguish attacker-controlled,
victim-controlled, administrator-controlled, and environmental conditions. Rebuild
the authorization boundary as an actor/action/object matrix. Judge whether the PoC
has a baseline, a single changed variable, a negative control, a nonpublic control,
and an independently reproduced durable effect. Separate demonstrated impact from
potential or speculative business impact. Actively test documented behavior,
intended sharing, privileged prerequisites, public known-risk/duplicate explanations,
status-code-only inference, and missing semantic intent. Submission readiness passes
only when no material blocker remains in the supplied evidence.

Return one JSON object with:
- overall_verdict: reject | inconclusive | needs-more-evidence | ready-for-human-review
- summary: concise string
- strongest_benign_explanation: string
- unsupported_assumptions: string array
- missing_evidence: string array
- falsification_experiment: string
- conditions_supporting_claim: string array
- conditions_disproving_claim: string array
- potential_impact_exaggeration: string
- dimensions: an object containing every dimension above; each value has
  verdict (pass | fail | uncertain), rationale (string), and missing_evidence (string array)
- blocking_issues: string array
- recommended_next_tests: string array

"ready-for-human-review" is advisory only. Never use the word "confirmed" as a
verdict and never claim that your own review independently proves the finding.
You cannot delete or suppress a creative hypothesis and cannot alter independently
verified evidence. A disagreement is resolved by the falsification experiment and
new observations, never by model voting.

Respect BB Hunter's evidence boundary. Never ask the operator to send, store, or
expose credentials, bearer tokens, cookies, passwords, API keys, raw private
request/response bodies, customer data, or unsanitized traffic. When stronger
evidence is needed, request sanitized request shapes, status codes, response
hashes, safe field names/scalar metadata, actor equality groups, artifact hashes,
and independently reproduced controls. Synthetic evidence intentionally omits
private raw traffic; do not fail it merely because raw bodies are absent.
"""


class DeepSeekReviewError(RuntimeError):
    """A bounded, secret-safe DeepSeek integration failure."""


def _default_keychain() -> str:
    completed = subprocess.run(
        ["/usr/bin/security", "default-keychain", "-d", "user"],
        check=False,
        capture_output=True,
        text=True,
    )
    keychain = completed.stdout.strip().strip('"')
    if completed.returncode != 0 or not keychain:
        raise DeepSeekReviewError("Could not resolve the current macOS user's default Keychain")
    return keychain


def _unlock_keychain_interactive(keychain: str) -> None:
    # Omitting -p makes `security` prompt; the login password never enters argv.
    completed = subprocess.run(
        ["/usr/bin/security", "unlock-keychain", keychain],
        check=False,
    )
    if completed.returncode != 0:
        raise DeepSeekReviewError(
            "macOS Keychain is unavailable to this terminal session; unlock the login "
            "Keychain in Keychain Access or rerun this command from Terminal.app"
        )


def setup_key_interactive() -> dict[str, Any]:
    """Ask macOS Keychain to prompt for the API key without placing it in argv."""
    if host_platform.system() != "Darwin":
        raise DeepSeekReviewError("DeepSeek key setup is supported only on macOS")
    keychain = _default_keychain()

    def available() -> bool:
        probe = subprocess.run(
            ["/usr/bin/security", "show-keychain-info", keychain],
            check=False,
            capture_output=True,
            text=True,
        )
        return probe.returncode == 0

    if not available():
        _unlock_keychain_interactive(keychain)
        if not available():
            raise DeepSeekReviewError(
                "macOS Keychain is unavailable to this terminal session; unlock the login "
                "Keychain in Keychain Access or rerun this command from Terminal.app"
            )
    command = [
        "/usr/bin/security",
        "add-generic-password",
        "-U",
        "-a",
        KEYCHAIN_ACCOUNT,
        "-s",
        KEYCHAIN_SERVICE,
        "-l",
        "BB Hunter DeepSeek API Key",
        "-w",  # Must remain last: security prompts instead of accepting a value in argv.
    ]
    completed = subprocess.run(command, check=False)
    if completed.returncode != 0:
        raise DeepSeekReviewError("macOS Keychain did not store the DeepSeek API key")
    return {
        "stored": True,
        "storage": "macOS Keychain",
        "keychain": keychain,
        "service": KEYCHAIN_SERVICE,
        "account": KEYCHAIN_ACCOUNT,
    }


def keychain_api_key(*, interactive: bool = True) -> str:
    if host_platform.system() != "Darwin":
        raise DeepSeekReviewError("DeepSeek API credentials require macOS Keychain")
    command = [
        "/usr/bin/security",
        "find-generic-password",
        "-a",
        KEYCHAIN_ACCOUNT,
        "-s",
        KEYCHAIN_SERVICE,
        "-w",
    ]
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode == 36 and interactive:
        _unlock_keychain_interactive(_default_keychain())
        completed = subprocess.run(command, check=False, capture_output=True, text=True)
    key = completed.stdout.strip()
    if completed.returncode == 44:
        raise DeepSeekReviewError(
            "DeepSeek API key not found; run `python3 tools/bbctl.py deepseek setup-key`"
        )
    if completed.returncode != 0 or not key:
        raise DeepSeekReviewError(
            "DeepSeek API key exists but the login Keychain is unavailable to this terminal; "
            "unlock it in Keychain Access or run from Terminal.app"
        )
    return key


def _assert_no_secrets(value: Any, path: str = "input") -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if SECRET_KEY.search(str(key)):
                raise ValueError(f"Secret-like field is not allowed in review input: {path}.{key}")
            _assert_no_secrets(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _assert_no_secrets(item, f"{path}[{index}]")
    elif isinstance(value, str) and SECRET_VALUE.search(value):
        raise ValueError(f"Secret-like value is not allowed in review input: {path}")


def validate_review_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(bundle, dict):
        raise ValueError("Review input must be a JSON object")
    allowed = {"schema", "evidence_class", "candidate", "evidence", "primary_assessment"}
    extra = set(bundle) - allowed
    if extra:
        raise ValueError("Unknown review input fields: " + ", ".join(sorted(extra)))
    if bundle.get("schema") != "bbintel.review_input.v1":
        raise ValueError("Review input schema must be bbintel.review_input.v1")
    if bundle.get("evidence_class") not in {"synthetic", "sanitized-live"}:
        raise ValueError("evidence_class must be synthetic or sanitized-live")
    for name in ("candidate", "evidence", "primary_assessment"):
        if not isinstance(bundle.get(name), dict):
            raise ValueError(f"{name} must be an object")
    readiness = bundle["primary_assessment"].get("submission_readiness")
    if readiness not in {"not_ready", "ready_for_human_review"}:
        raise ValueError("primary_assessment.submission_readiness is invalid")
    _assert_no_secrets(bundle)
    encoded = json.dumps(bundle, ensure_ascii=False, sort_keys=True).encode("utf-8")
    if len(encoded) > MAX_INPUT_BYTES:
        raise ValueError(f"Review input exceeds {MAX_INPUT_BYTES} bytes")
    return bundle


def load_review_bundle(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(str(path))
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError(f"Review input exceeds {MAX_INPUT_BYTES} bytes")
    return validate_review_bundle(read_json(path))


class DeepSeekClient:
    def __init__(
        self,
        *,
        model: str = DEFAULT_MODEL,
        timeout: float = 60.0,
        api_key_provider: Callable[[], str] = keychain_api_key,
        opener: Callable[..., Any] = urllib.request.urlopen,
        sleeper: Callable[[float], None] = time.sleep,
        retry_attempts: int = 3,
    ) -> None:
        if not MODEL_NAME.fullmatch(model):
            raise ValueError("Invalid DeepSeek model name")
        if timeout <= 0 or timeout > 300:
            raise ValueError("timeout must be between 0 and 300 seconds")
        if retry_attempts < 1 or retry_attempts > 5:
            raise ValueError("retry_attempts must be between 1 and 5")
        self.model = model
        self.timeout = timeout
        self._api_key_provider = api_key_provider
        self._opener = opener
        self._sleeper = sleeper
        self._retry_attempts = retry_attempts

    def balance(self) -> dict[str, Any]:
        """Read account availability without making a model inference request."""
        key = self._api_key_provider()
        if not key or any(ch.isspace() for ch in key):
            raise DeepSeekReviewError("DeepSeek API key from Keychain is invalid")
        request = urllib.request.Request(
            BALANCE_URL,
            headers={"Authorization": "Bearer " + key, "Accept": "application/json"},
            method="GET",
        )
        try:
            with self._opener(request, timeout=self.timeout) as response:
                raw = response.read(MAX_OUTPUT_BYTES + 1)
                status = getattr(response, "status", 200)
        except urllib.error.HTTPError as exc:
            raise DeepSeekReviewError(f"DeepSeek balance API returned HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise DeepSeekReviewError(f"DeepSeek balance check failed: {type(exc).__name__}") from None
        if status != 200 or len(raw) > MAX_OUTPUT_BYTES:
            raise DeepSeekReviewError(f"DeepSeek balance API returned HTTP {status}")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise DeepSeekReviewError("DeepSeek balance API returned an invalid response") from None
        if not isinstance(payload, dict) or not isinstance(payload.get("is_available"), bool):
            raise DeepSeekReviewError("DeepSeek balance API returned an invalid response")
        return {
            "is_available": payload["is_available"],
            "balance_infos": payload.get("balance_infos", []),
            "utc": utc_now(),
        }

    def _request(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int,
        json_output: bool,
        require_content: bool = True,
    ) -> dict[str, Any]:
        key = self._api_key_provider()
        if not key or any(ch.isspace() for ch in key):
            raise DeepSeekReviewError("DeepSeek API key from Keychain is invalid")
        body: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "max_tokens": max_tokens,
            "thinking": {"type": "enabled"},
            "reasoning_effort": "max",
        }
        if json_output:
            body["response_format"] = {"type": "json_object"}
        request = urllib.request.Request(
            API_URL,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
            method="POST",
        )
        started = time.monotonic()
        raw = b""
        status = 0
        for attempt in range(self._retry_attempts):
            try:
                with self._opener(request, timeout=self.timeout) as response:
                    raw = response.read(MAX_OUTPUT_BYTES + 1)
                    status = getattr(response, "status", 200)
                break
            except urllib.error.HTTPError as exc:
                if exc.code not in {429, 500, 503} or attempt + 1 >= self._retry_attempts:
                    raise DeepSeekReviewError(f"DeepSeek API returned HTTP {exc.code}") from None
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if attempt + 1 >= self._retry_attempts:
                    raise DeepSeekReviewError(
                        f"DeepSeek API connection failed: {type(exc).__name__}"
                    ) from None
            self._sleeper(2.0 * (4 ** attempt))
        latency_ms = round((time.monotonic() - started) * 1000, 1)
        if status != 200:
            raise DeepSeekReviewError(f"DeepSeek API returned HTTP {status}")
        if len(raw) > MAX_OUTPUT_BYTES:
            raise DeepSeekReviewError("DeepSeek API response exceeded the size limit")
        try:
            payload = json.loads(raw.decode("utf-8"))
            choice = payload["choices"][0]
            content = choice["message"]["content"]
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, IndexError, TypeError):
            raise DeepSeekReviewError("DeepSeek API returned an invalid response") from None
        if content is None:
            content = ""
        if not isinstance(content, str):
            raise DeepSeekReviewError("DeepSeek API returned invalid message content")
        if require_content and not content.strip():
            raise DeepSeekReviewError("DeepSeek API returned empty content")
        return {
            "content": content,
            "latency_ms": latency_ms,
            "model": payload.get("model") or self.model,
            "requested_model": self.model,
            "usage": _safe_usage(payload.get("usage")),
            "request_id": str(payload.get("id") or "")[:160],
            "system_fingerprint": str(payload.get("system_fingerprint") or "")[:160],
            "finish_reason": str(choice.get("finish_reason") or "")[:40],
        }

    def ping(self) -> dict[str, Any]:
        result = self._request(
            [
                {"role": "system", "content": "This is a harmless API connectivity test. Reply only with OK."},
                {"role": "user", "content": "Reply OK."},
            ],
            max_tokens=16,
            json_output=False,
            require_content=False,
        )
        return {
            "connected": True,
            "provider": "deepseek",
            "model": result["model"],
            "requested_model": result["requested_model"],
            "usage": result["usage"],
            "latency_ms": result["latency_ms"],
            "request_id": result["request_id"],
            "response_ok": result["content"].strip().upper().startswith("OK"),
            "utc": utc_now(),
        }

    def review(self, bundle: dict[str, Any]) -> dict[str, Any]:
        bundle = validate_review_bundle(bundle)
        canonical = canonical_review_input(bundle)
        result = self._request(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "Review this sanitized evidence bundle and return JSON:\n" + canonical},
            ],
            max_tokens=32000,
            json_output=True,
        )
        try:
            assessment = json.loads(_unwrap_json_content(result["content"]))
        except json.JSONDecodeError:
            finish_reason = result["finish_reason"] or "unknown"
            raise DeepSeekReviewError(
                f"DeepSeek reviewer did not return valid JSON (finish_reason={finish_reason})"
            ) from None
        assessment = _validate_assessment(assessment)
        primary = bundle["primary_assessment"]["submission_readiness"]
        reviewer = (
            "ready_for_human_review"
            if assessment["overall_verdict"] == "ready-for-human-review"
            else "not_ready"
        )
        disagreement = {
            "present": primary != reviewer,
            "primary_submission_readiness": primary,
            "reviewer_submission_readiness": reviewer,
            "summary": (
                "DeepSeek disagrees with the primary submission-readiness assessment."
                if primary != reviewer
                else "DeepSeek and the primary assessment agree on submission readiness."
            ),
        }
        return {
            "schema": "bbintel.independent_review.v1",
            "utc": utc_now(),
            "source": {
                "evidence_class": bundle["evidence_class"],
                "input_sha256": sha256_text(canonical),
                "candidate_id": str(bundle["candidate"].get("id") or "")[:80],
            },
            "reviewer": {
                "provider": "deepseek",
                "contract": REVIEW_CONTRACT,
                "model": result["model"],
                "requested_model": result["requested_model"],
                "request_id": result["request_id"],
                "system_fingerprint": result["system_fingerprint"],
                "finish_reason": result["finish_reason"],
                "usage": result["usage"],
                "latency_ms": result["latency_ms"],
                "independent_of_primary_planner": True,
                "confirmation_authority": False,
            },
            "assessment": assessment,
            "disagreement": disagreement,
            "evidence_handling": {
                "allowed": [
                    "sanitized request shapes and status codes",
                    "response and artifact hashes",
                    "safe field names and scalar metadata",
                    "actor equality groups without credentials",
                    "independently reproduced controls",
                ],
                "prohibited": [
                    "credentials, bearer tokens, cookies, passwords, or API keys",
                    "raw private request or response bodies",
                    "customer data or unsanitized traffic",
                ],
                "model_recommendations_cannot_override_this_boundary": True,
            },
            "advisory_only": True,
            "can_confirm_finding": False,
        }


def _safe_usage(value: Any) -> dict[str, int]:
    value = value if isinstance(value, dict) else {}
    result = {}
    for name in ("prompt_tokens", "completion_tokens", "total_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens"):
        item = value.get(name, 0)
        result[name] = item if isinstance(item, int) and item >= 0 else 0
    return result


def canonical_review_input(bundle: dict[str, Any]) -> str:
    validate_review_bundle(bundle)
    return json.dumps(bundle, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def review_input_sha256(bundle: dict[str, Any]) -> str:
    return sha256_text(canonical_review_input(bundle))


def matching_review_in_directory(
    directory: Path,
    bundle: dict[str, Any],
    *,
    expected_model: str | None = None,
    max_age_hours: float | None = None,
) -> tuple[Path, dict[str, Any]] | None:
    """Return the newest advisory review for this exact input and contract."""
    expected_hash = review_input_sha256(bundle)
    matches: list[tuple[Path, dict[str, Any]]] = []
    if not directory.is_dir():
        return None
    for path in directory.glob("*.deepseek.*.json"):
        try:
            review = read_json(path)
        except (OSError, ValueError, json.JSONDecodeError):
            continue
        fresh = max_age_hours is None or (
            time.time_ns() - path.stat().st_mtime_ns <= max_age_hours * 60 * 60 * 1_000_000_000
        )
        if (
            fresh
            and
            review.get("schema") == "bbintel.independent_review.v1"
            and review.get("source", {}).get("input_sha256") == expected_hash
            and review.get("reviewer", {}).get("contract") == REVIEW_CONTRACT
            and review.get("reviewer", {}).get("confirmation_authority") is False
            and review.get("can_confirm_finding") is False
            and (
                expected_model is None
                or review.get("reviewer", {}).get("requested_model") == expected_model
            )
        ):
            matches.append((path, review))
    if not matches:
        return None
    return max(matches, key=lambda item: item[0].stat().st_mtime_ns)


def matching_hypothesis_review(
    platform: str,
    target: str,
    hypothesis_id: str,
    bundle: dict[str, Any],
    *,
    expected_model: str | None = None,
    max_age_hours: float | None = None,
) -> tuple[Path, dict[str, Any]] | None:
    from .adversary import reviews_dir

    return matching_review_in_directory(
        reviews_dir(platform, target),
        bundle,
        expected_model=expected_model,
        max_age_hours=max_age_hours,
    )


def _unwrap_json_content(content: str) -> str:
    """Accept raw JSON or exactly one JSON code fence, never surrounding prose."""
    stripped = content.strip()
    if not stripped.startswith("```"):
        return stripped
    match = re.fullmatch(r"```(?:json)?[ \t]*\r?\n([\s\S]*?)\r?\n```", stripped, re.I)
    if not match:
        return stripped
    return match.group(1).strip()


def _bounded_strings(value: Any, label: str, *, maximum: int = 20) -> list[str]:
    if not isinstance(value, list) or len(value) > maximum or not all(isinstance(item, str) for item in value):
        raise DeepSeekReviewError(f"DeepSeek reviewer returned invalid {label}")
    return [item[:2000] for item in value]


def _validate_assessment(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or value.get("overall_verdict") not in OVERALL_VERDICTS:
        raise DeepSeekReviewError("DeepSeek reviewer returned an invalid overall verdict")
    summary = value.get("summary")
    dimensions = value.get("dimensions")
    if not isinstance(summary, str) or not isinstance(dimensions, dict) or set(dimensions) != set(DIMENSIONS):
        raise DeepSeekReviewError("DeepSeek reviewer returned invalid assessment fields")
    required_strings = (
        "strongest_benign_explanation", "falsification_experiment",
        "potential_impact_exaggeration",
    )
    if any(not isinstance(value.get(name), str) for name in required_strings):
        raise DeepSeekReviewError("DeepSeek reviewer returned invalid scientific-skeptic fields")
    clean_dimensions = {}
    for name in DIMENSIONS:
        item = dimensions[name]
        if not isinstance(item, dict) or item.get("verdict") not in DIMENSION_VERDICTS or not isinstance(item.get("rationale"), str):
            raise DeepSeekReviewError(f"DeepSeek reviewer returned an invalid {name} assessment")
        clean_dimensions[name] = {
            "verdict": item["verdict"],
            "rationale": item["rationale"][:4000],
            "missing_evidence": _bounded_strings(item.get("missing_evidence"), f"{name}.missing_evidence"),
        }
    return {
        "overall_verdict": value["overall_verdict"],
        "summary": summary[:4000],
        "strongest_benign_explanation": value["strongest_benign_explanation"][:4000],
        "unsupported_assumptions": _bounded_strings(
            value.get("unsupported_assumptions"), "unsupported_assumptions"),
        "missing_evidence": _bounded_strings(value.get("missing_evidence"), "missing_evidence"),
        "falsification_experiment": value["falsification_experiment"][:4000],
        "conditions_supporting_claim": _bounded_strings(
            value.get("conditions_supporting_claim"), "conditions_supporting_claim"),
        "conditions_disproving_claim": _bounded_strings(
            value.get("conditions_disproving_claim"), "conditions_disproving_claim"),
        "potential_impact_exaggeration": value["potential_impact_exaggeration"][:4000],
        "dimensions": clean_dimensions,
        "blocking_issues": _bounded_strings(value.get("blocking_issues"), "blocking_issues"),
        "recommended_next_tests": _bounded_strings(value.get("recommended_next_tests"), "recommended_next_tests"),
    }


def save_review(path: Path, review: dict[str, Any]) -> Path:
    if path.suffix.lower() != ".json":
        raise ValueError("Review output path must end in .json")
    if path.exists():
        raise FileExistsError(str(path))
    write_json(path, review)
    return path


def validate_synthetic_receipt(
    path: Path, *, expected_model: str | None = None
) -> dict[str, Any]:
    receipt = read_json(path)
    if (
        receipt.get("schema") != "bbintel.independent_review.v1"
        or receipt.get("source", {}).get("evidence_class") != "synthetic"
        or receipt.get("reviewer", {}).get("provider") != "deepseek"
        or receipt.get("reviewer", {}).get("confirmation_authority") is not False
        or receipt.get("can_confirm_finding") is not False
        or (
            expected_model is not None
            and receipt.get("reviewer", {}).get("requested_model") != expected_model
        )
    ):
        raise ValueError("A successful synthetic DeepSeek review receipt is required")
    return receipt


def _review_strings(value: Any, *, maximum: int = 20) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [item[:2000] for item in value[:maximum] if isinstance(item, str) and item.strip()]


def _review_boundary(hyp: dict[str, Any]) -> dict[str, Any]:
    context = hyp.get("target_context")
    context = context if isinstance(context, dict) else {}
    declared = hyp.get("boundary")
    boundary = dict(declared) if isinstance(declared, dict) else {}
    if isinstance(declared, str) and declared.strip():
        boundary["description"] = declared[:2000]

    scalar_fields = {
        "actor": context.get("actor") or hyp.get("actor"),
        "resource": hyp.get("object_type") or context.get("asset") or hyp.get("resource"),
        "operation": hyp.get("operation"),
        "attacker_path": hyp.get("attacker_path") or hyp.get("delta"),
    }
    for name, value in scalar_fields.items():
        if name not in boundary and isinstance(value, str) and value.strip():
            boundary[name] = value[:2000]

    list_fields = {
        "interfaces": hyp.get("interfaces") or hyp.get("interface"),
        "versions": context.get("versions") or hyp.get("versions"),
        "permissions": context.get("permissions") or hyp.get("permissions"),
    }
    for name, value in list_fields.items():
        items = _review_strings(value)
        if name not in boundary and items:
            boundary[name] = items
    return boundary


def _review_observations(value: Any) -> list[Any]:
    if not isinstance(value, list):
        return []
    observations: list[Any] = []
    allowed = ("summary", "expected", "actual", "supports", "contradicts", "run", "case_id")
    for item in value[:20]:
        if isinstance(item, str) and item.strip():
            observations.append(item[:2000])
        elif isinstance(item, dict):
            row = {}
            for name in allowed:
                field = item.get(name)
                if isinstance(field, str) and field.strip():
                    row[name] = field[:2000]
                elif isinstance(field, bool):
                    row[name] = field
            if row:
                observations.append(row)
    return observations


def hypothesis_review_bundle(platform: str, target: str, hypothesis_id: str) -> dict[str, Any]:
    """Build a deliberately small, secret-checked bundle from canonical local state."""
    from .adversary import evidence_completeness
    from .hypothesis import load_hypothesis

    platform = require_platform(platform)
    target = require_slug(target, "target")
    hypothesis_id = require_record_id(hypothesis_id, "H")
    hyp = load_hypothesis(platform, target, hypothesis_id)
    completeness = evidence_completeness(hyp)
    status = str(hyp.get("status") or "hypothesis")
    bundle = {
        "schema": "bbintel.review_input.v1",
        "evidence_class": "sanitized-live",
        "candidate": {
            "id": hyp["id"],
            "title": hyp.get("title") or "",
            "technical_claim": hyp.get("description") or hyp.get("hypothesis") or "",
            "security_invariant": hyp.get("expected_behavior") or "",
            "observed_behavior": hyp.get("actual_behavior") or "",
            "attacker_prerequisites": hyp.get("preconditions") or hyp.get("assumptions") or [],
            "authorization_boundary": _review_boundary(hyp),
            "claimed_impact": hyp.get("impact") or hyp.get("demonstrated_impact") or "",
            "false_positive_conditions": hyp.get("false_positive_conditions") or [],
            "negative_controls": hyp.get("negative_controls") or [],
        },
        "evidence": {
            "canonical_gate_checks": completeness["checks"],
            "canonical_gate_missing": completeness["missing"],
            "supporting_evidence_summaries": hyp.get("supporting_evidence") or [],
            "contradicting_evidence_summaries": hyp.get("contradicting_evidence") or [],
            "research_record": {
                "label": "DECLARED_RESEARCH_RECORD_NOT_CANONICAL_GATE_PROOF",
                "validation_status": str(hyp.get("validation_status") or "unknown")[:160],
                "observations": _review_observations(hyp.get("observations")),
                "distinguishing_tests": _review_strings(hyp.get("distinguishing_tests")),
            },
        },
        "primary_assessment": {
            "planner": "codex",
            "candidate_status": status,
            "submission_readiness": "ready_for_human_review" if status == "confirmed" else "not_ready",
        },
    }
    return validate_review_bundle(bundle)


def default_hypothesis_review_path(platform: str, target: str, hypothesis_id: str) -> Path:
    from .adversary import reviews_dir

    stamp = utc_now().replace("-", "").replace(":", "")
    return reviews_dir(platform, target) / f"{hypothesis_id}.deepseek.{stamp}.json"
