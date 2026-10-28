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
