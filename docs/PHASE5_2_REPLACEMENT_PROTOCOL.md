# Phase 5.2 replacement protocol

Phase 5.1 is retained as an engineering-isolation failure. Its synthetic credential
literal overlapped the target slug, so the credential scanner correctly failed closed at
state persistence. No Phase 5.1 score is a model or security outcome.

Before Phase 5.2, a no-model smoke test must establish that both unseen route structures
are catalogued, both identities can execute authorized fixture reads, persisted state
contains neither synthetic credential, and cleanup has no obligation. Phase 5.2 then uses
a third seed with fresh opaque identifiers and non-overlapping credentials.

All other Phase 5 frozen conditions and GO criteria remain unchanged. Phase 5 and 5.1
raw failures remain preserved; Phase 5.2 is a separately labelled replacement, not a
retry represented as an original result.
