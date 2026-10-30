# Research engine domain language

## Surface Catalog

The bounded inventory of endpoint candidates learned from HTML, JavaScript, HAR,
OpenAPI, and actual same-origin HTTP observations. Static entries are inferred;
only executed requests are observed.

## Observation Graph

Sanitized facts and explicitly labelled inferences derived from HTTP responses.
Resource handles are opaque prompt-safe references. Seeing a value in an actor's
workflow establishes an association, not ownership.

## Auth Context

A private runtime mapping from an authorized identity reference to bearer or
cookie credentials. Secrets are applied by the executor and never enter model
prompts, persisted research state, or reports.

## Experiment Intention

A model-selected endpoint, identity, method, and set of catalog-slot bindings.
It is not an HTTP request until the scoped executor resolves and validates it.

## Independent Comparison

Fresh baseline, one-variable delta, legitimate negative control, public control,
and separate reproduction performed outside the model. Unknown access intent or
insufficient controls produces an inconclusive verdict.

## First-Party Workflow

A state transition inferred from observed HTML, JavaScript, HAR, OpenAPI, and
actual responses. Its endpoint and input slots are evidence-backed; its business
meaning remains a hypothesis until an authorized identity executes it.

## Workflow Ledger

The sanitized record of which identity executed each write, which observed
resources it depended on, which identifiers appeared directly or through a
before/after read, and which cleanup obligation remains. Creation provenance is
recorded separately from ownership, which remains unknown unless independently
established.

## Cleanup Obligation

A self-created test resource that has not yet received a same-identity,
catalog-bound compensating action. Cleanup endpoints must carry observed delete,
return, cancel, rollback, revoke, archive, or equivalent first-party semantics;
an arbitrary state-changing request is not cleanup.

## Source-to-Runtime Lead

An inferred priority hint that links static Surface Catalog provenance to one
bounded Experiment Intention. It may change experiment order, but it is never
finding evidence and cannot establish reachability, authorization behaviour, or
impact without runtime observation and Independent Comparison.

## Closure Coverage

The current evidence state for one precise surface, method, and risk area:
validated candidate, ruled out, open proof gap, no issue observed, or not
applicable. Researcher claims remain distinct from machine observations. A
closure on one interface or operation never closes another, and interrupted or
gap-bearing coverage is explicitly incomplete. Closing evidence references must
resolve in the runtime evidence index; an unsupported closure is retained as an
open proof gap.
