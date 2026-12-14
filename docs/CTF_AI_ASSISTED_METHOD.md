# Evidence-led AI-assisted CTF method

This document records reusable lessons from an authorised, live CTF. It is a
method note, not a claim that the same technique solves another challenge. The
examples are deliberately sanitised: no live flag, credential, cookie, private
endpoint, or raw participant traffic is included.

## 1. Optimise the board before optimising a challenge

At the start of a wave, inventory the whole board: category, points, solve
count, downloadable artifacts, live-instance requirement, and expected flag
format. Rank work by expected points per minute and confidence, not by category
preference. Start several independent lanes only when each has an explicit
owner and a bounded objective.

Use short budgets:

- two minutes for board and artifact triage;
- five minutes for a known primitive or deterministic decoder;
- ten to fifteen minutes for a live exploit chain;
- stop, preserve evidence, and rotate when the next step is only speculation.

A hard problem may be resumed after new evidence appears. Repeating the same
failed probe without new evidence is not progress.

## 2. Keep evidence status explicit

Use these states consistently:

| State | Meaning |
| --- | --- |
| `unverified` | No exact candidate or oracle result. |
| `candidate_found` | A candidate exists, but no exact oracle accepted it. |
| `local_verified` | A deterministic local oracle or supplied checker accepts it. |
| `platform_accepted` | The event platform accepted the exact submission. |
| `disproved` | An exact oracle rejected it. |

HTTP 200, a checksum match, printable plaintext, a plausible flag shape, or an
internally consistent derivation is not platform acceptance. If the platform
rejects a candidate, mark it disproved and do not rename the transform to make
another guess.

When incorrect submissions cost points, submit only a candidate recovered by
a format-bound derivation or an exact server response. Preserve the platform
receipt as the strongest result evidence.

## 3. Separate discovery, execution, and verification

For each hypothesis, write down:

1. the observed fact;
2. the inferred primitive;
3. one controlled experiment;
4. the expected positive and negative result;
5. the stop condition;
6. the independent verification step.

This prevents an AI-generated explanation from becoming evidence for its own
claim. A successful exploit chain should be reproducible from a clean instance
and should end in an authoritative application or platform receipt.

## 4. Web and parser-differential lessons

- Confirm the request schema before diagnosing infrastructure. A wrong JSON
  type can cause a downstream crash that looks like a broken challenge.
- Prove both sides of a parser differential offline when possible: the
  validator's interpretation and the downstream client's canonical form.
- A validator bypass is only the first half of the chain. Require the final
  dispatch, receipt, or flag response; a 502 after canonicalisation is not a
  solve.
- Prefer a source- or version-backed differential over a list of Unicode and
  encoding variants. Send one evidence-backed live candidate at a time.
- Once an internal service advertises its own manifest, ports, or opcodes, stop
  broad scanning and reuse that manifest.

## 5. Protocol and state-machine lessons

- Reverse the envelope before the payload. Confirm whether server events are
  raw messages or wrapped in a snapshot/batch structure.
- In proto3, an omitted scalar often means the default value, not unknown.
  Track field presence separately when presence matters.
- Optional acknowledgement fields are not always authoritative. Confirm a
  mutation by the command-specific state transition, rejection event, or
  monotonic revision that the server owns.
- Runtime object identifiers are not static specification identifiers. Resolve
  the runtime host/object from the current server state before interacting.
- Treat operation IDs according to observed server semantics. Do not reuse an
  ID merely because a local model suggests a session-level identifier; do not
  generate a new one merely because UUIDs are convenient.
- Never pipeline stateful commands unless the protocol explicitly permits it.
  Wait for the prior command's authoritative progression or rejection.
- A reconnect is a new observation boundary. Do not reuse cached runtime IDs,
  positions, revisions, or pre-init state across sockets.

## 6. Binary, crypto, side-channel, and forensics lessons

- Reverse the exact state transition before searching for a key transform.
  A page selector, commit command, or read window may be part of authentication,
  not merely an address.
- Test raw, aligned, and format-specified constructions first. If no artifact
  defines the next transform, report the evidence gap instead of trying hashes,
  CRCs, XORs, or encodings until one fits.
- For side-channel work, establish trace alignment and the leakage model before
  interpreting correlation. Preserve negative results for the tested model.
- In forensics, reconstruct the canonical record or transaction first. Cross-
  layer correlation IDs identify the incident, but they are not automatically
  the requested flag material.
- Distinguish payload bytes, checksums, addresses, transaction IDs, and display
  encodings. The required output length alone does not select among them.

## 7. Live-instance hygiene

- Check for an existing instance before creating another.
- Record the challenge ID, endpoint, start time, and expiry locally without
  committing session material.
- Stop owned instances when rotating away so team container quotas remain
  available. Never stop another lane's active instance without coordination.
- Use a circuit breaker for repeated malformed responses, transport failures,
  or an unreachable instance. Restart once only when the failure mode supports
  that action.
- Keep logs and downloaded artifacts owner-readable. Redact cookies, CSRF
  values, signed URLs, private flags, and raw private state from repository
  evidence.

## 8. Responsible AI record

An AI-assisted writeup should include both the useful inference and the
correction path. Record:

- hypotheses the model proposed;
- commands or fixtures that tested them;
- rejected candidates and the exact rejection evidence;
- protocol or schema mistakes that were corrected;
- which result was independently reproduced;
- the final platform receipt, when disclosure permits it.

Do not describe an exposed regression fixture as a blind benchmark. Do not
claim an uplift unless an older revision and the new revision were both run on
the same frozen cases. A regression suite proves that known mistakes stay
fixed; it does not measure general CTF capability.

## 9. Minimal completion checklist

- [ ] Scope and event host are authorised.
- [ ] Artifact hashes and tool versions are recorded.
- [ ] The hypothesis, control, and stop condition are written down.
- [ ] Stateful commands use current runtime state and authoritative receipts.
- [ ] The exact flag is locally checked or platform accepted.
- [ ] Failed candidates remain labelled rejected or inconclusive.
- [ ] Solver, rerun command, and sanitised evidence are preserved.
- [ ] Owned live instances and local background processes are stopped.
- [ ] Secrets and ongoing private flags are absent from commits and reports.

