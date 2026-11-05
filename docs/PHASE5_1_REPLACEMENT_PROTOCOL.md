# Phase 5.1 replacement protocol

The original Phase 5 frozen run is retained and classified engineering NO-GO: all eight
arms stopped before a model call because the Surface Catalog rejected previously unseen
`/v8` and `/service` routes. It is not a negative security or model outcome.

This replacement is frozen after diagnosing that observability defect and before another
run. It uses the same matched A/B design and scoring from
`PHASE5_EXPERIMENT_SELECTION_PROTOCOL.md`, but a new seed and therefore new opaque
identifiers. The only additional engineering change is generic support for any numeric
version prefix and service/gateway/backend API prefixes. No fixture root, evidence path,
winning experiment or oracle answer is added to the planner.

The original raw run remains authoritative for the failure. Phase 5.1 is reported
separately and cannot be represented as a retry of the original. If any arm again fails
before model execution, or if matched budgets diverge, the affected comparison is
INCONCLUSIVE. Discovery GO criteria remain unchanged: improvement on at least two
structurally distinct fixtures with no added false confirmation and complete cleanup.
