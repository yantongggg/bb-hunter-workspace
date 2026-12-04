---
name: public-issue-timeline
description: Map the public history of a supplied or already documented software issue. Use for defensive issue deduplication, release provenance, documented fix status, and checking whether a publicly available artifact is listed in program scope.
---

# Public Issue Timeline

Read the workspace's `AGENTS.md` and `SOURCE_OF_TRUTH.md` before saving records. For evidence and status, use [Researcher Protocol](../bb-researcher-protocol/SKILL.md).

## Check the scope and artifact

1. Record the official policy URL, date checked, exact asset listing, exclusions, and bounty eligibility. Identify any gaps in what the policy confirms.
2. Record the official public source, SDK, package, or binary URL, the exact tag or version, and whether access requires sign-in or a hosted account. Distinguish source availability, download access, and offline usability.

## Build the timeline

1. Start with a supplied description or a public advisory, issue, or pull request. Match the product, component, versions, and documented behavior. Record whether the match is exact, related, or uncertain.
2. Cross-check official advisories, issue and PR history, changelogs, and release tags. Where the public record names a relevant commit, follow renamed paths and verify whether the release tag contains that commit. Record the earliest date supported by the sources you checked and distinguish commit, release, report, and disclosure dates.
3. Record documented resolution status and the first confirmed fixed release when known. An old public record establishes prior visibility. A closed issue or merged patch alone leaves the shipped fix status uncertain. A missing public match leaves private report history unknown.

## Return the evidence

List the asset, scope result, artifact access, earliest substantiated public record, source links, version history, and open questions. Record an earlier private report date only when the user supplies it and keep it in private case notes. Use this skill for provenance, known-issue deduplication, and defensive version review.
