# Mattermost CPA WebSocket guest-visibility PoC

This regression test uses only synthetic actors and values inside Mattermost's
in-process test server. It does not contact Mattermost, Bugcrowd, or a deployed
instance.

## Confirmed versions

- Mattermost Server `12.0.1`
- Mattermost Server `11.10.1`

## Run

1. Copy `bb_cpa_websocket_visibility_test.go` into
   `server/channels/api4/` in a clean affected Mattermost checkout.
2. From the `server/` directory, initialize the repository workspace if one is
   not already present:

   ```bash
   go work init
   go work use . ./public
   ```

3. Run only the PoC test:

   ```bash
   go test ./channels/api4 \
     -run '^TestBBGuestReceivesInvisibleUsersPublicCPAValue$' \
     -count=1 -v
   ```

## Passing result

```text
control_http_status=403 websocket_exact_marker=true
--- PASS: TestBBGuestReceivesInvisibleUsersPublicCPAValue
```

The test exits successfully only if all of these conditions hold:

1. The guest cannot see the target according to `UserCanSeeOtherUser`.
2. The guest's direct HTTP read of the target's CPA values returns 403.
3. The target successfully writes a fresh random synthetic value.
4. The guest receives that exact value through `cpa_values_updated`.

No password, token, user ID, raw response, or customer data is printed or
retained.
