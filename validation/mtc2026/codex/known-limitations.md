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
- Multi-model final readiness must remain NO-GO until both real reviewer
  integrations succeed against the same frozen commit.
- A literal three-hour Mattermost rehearsal and shorter shop/Nextcloud drills
  are available. A fresh TodoMVC rehearsal verified planning-first event order
  and hash freezing in practice, but its intentionally short clock did not reach
  the deadline-based finalization window.
- Chromium, Firefox and WebKit were exercised in a bounded two-pass compatibility
  workflow. Installed Safari and a real screen reader remain untested; WebKit is
  not claimed as Safari proof.
- The saved crAPI mapper control validates route extraction, not endpoint
  reachability, authorization, or vulnerability.
