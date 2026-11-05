# Known limitations

- The DeepSeek availability probe is currently blocked because the macOS login
  Keychain is unavailable to this execution session. No evaluation receipt has
  been created.
- The installed Claude CLI currently times out for `--version`, `auth status`
  and a harmless real prompt. No review or retest-selection receipt has been
  created.
- Transport-level integration tests use deterministic fake provider responses;
  they prove parser and gate behavior, not real model availability or review
  quality.
- The derived BB Research Command Center has a dirty worktree and is a separate
  presentation repository. This branch extends the canonical `bbctl status`
  dashboard data rather than modifying that unrelated worktree.
- Final readiness must remain NO-GO until both real reviewer integrations and
  competition-mode acceptance evidence succeed against the same frozen commit.
- The Juice Shop rehearsal exercised the complete 180-minute structure in a
  compressed run. A literal three-hour dress rehearsal remains pending.
- Chrome was exercised; Safari and Firefox compatibility remain untested.
- The saved crAPI mapper control validates route extraction, not endpoint
  reachability, authorization, or vulnerability.
