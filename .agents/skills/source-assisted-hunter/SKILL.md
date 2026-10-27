---
name: source-assisted-hunter
description: "Use local source, OpenAPI, or client code to find authorization, state-machine, and variant bugs. Invoke for code-assisted research, root-cause analysis, or sibling-endpoint discovery."
---

# Source-assisted hunter

Work only on source the user already saved locally or that is in-scope and authorized. Do not clone arbitrary private repos.

## Method

1. Map controllers, policies, serializers, and jobs to routes already in the target model.
2. Find the authorization function for one object type. Search for sibling routes, jobs, GraphQL fields, and admin views that skip it.
3. For each miss: write a hypothesis (`delta` + object + operation) and a one-delta case. Do not report from code inspection alone.
4. After a confirmed bug, hunt **variants**: same missing guard on list/export/async/webhook/GraphQL node.
5. Record root cause as the missing check, parser, or transaction boundary — not the HTTP status.

```bash
python3 tools/ingest_surface.py openapi.json src/**/*.js --out platforms/<p>/<t>/surface.json
python3 tools/bbctl.py model build --platform <p> --target <t>
python3 tools/bbctl.py hypotheses expand --platform <p> --target <t>
```

## Output

Code-to-endpoint map, hypothesized missing checks, variant list, and the experiment that would confirm or disprove each one.
