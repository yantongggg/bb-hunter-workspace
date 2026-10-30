# HackerOne submission fields — Flags precompute context replay

## Title

Flags SDK signed precompute codes can be replayed across flag groups to force a different application variant

## Description

### Summary

`flags@4.4.0` signs only the compact bytes representing each precomputed value or option index. The signature does not bind those bytes to the ordered flag keys or their option definitions. During deserialization, the verified bytes are interpreted using whichever flag group the caller supplies.

As a result, a legitimate code obtained from one precomputed route can be copied into a different route in the same application and accepted as a different flag state. The attacker does not know `FLAGS_SECRET`, modify the token, or forge a signature.

The attached local-only PoC creates two routes sharing the documented application-wide secret. A valid public-route code for `public-banner=on` is replayed into a second route, where the same signed option index is interpreted as `release-channel=internal-preview`. The protected route returns a synthetic preview canary. Its own legitimate baseline code returns only `stable-release`.

### Steps To Reproduce

Requirements: Node.js 22 or newer.

1. Extract the attached artifact:

   ```bash
   unzip flags-precompute-context-replay-poc.zip
   cd flags-precompute-context-replay
   ```

2. Install the exact locked package:

   ```bash
   npm ci
   ```

3. Run the PoC:

   ```bash
   npm run poc
   ```

4. Observe all assertions pass:

   ```json
   {
     "package": "flags@4.4.0",
     "publicCodeAcceptedByPublicGroup": true,
     "legitimatePreviewBaseline": "stable-release",
     "replayedPublicCodeAcceptedByDifferentGroup": true,
     "replayedPublicCodeRecoveredPreviewCanary": true,
     "wrongSecretRejected": true,
     "tamperedCodeRejected": true
   }
   ```

The fixture starts only an ephemeral loopback HTTP server. It generates a new random 256-bit secret on every run and cleans up the listener automatically.

### Proof of concept

Attachment: `flags-precompute-context-replay-poc.zip`

SHA-256:

```text
300a20f159059d0496a140ed836a6452091eb1cf5cd2756e0a2db2d1f7048d8f
```

The package lock pins `flags@4.4.0`, which was the npm `latest` release when reproduced on 2026-10-29. The issue reproduced in three consecutive direct runs and one clean ZIP extraction run. An initial fresh-extraction command was accidentally run from the parent `/tmp` directory and failed before executing the PoC; rerunning from the extracted directory passed all assertions.

### Supporting Material/References

- `serialize()` converts each flag value to an option index or special byte, then signs only that byte array: https://github.com/vercel/flags/blob/0a9cecde4efbe05075b62d1ccad4855b7f743e30/packages/flags/src/lib/serialization.ts#L153-L206
- `deserialize()` verifies the signature, then maps each byte onto the caller-supplied flag key and options without checking the original group: https://github.com/vercel/flags/blob/0a9cecde4efbe05075b62d1ccad4855b7f743e30/packages/flags/src/lib/serialization.ts#L58-L105
- The public API describes the code as a signed string and requires callers to supply the flags used to create it: https://github.com/vercel/flags/blob/0a9cecde4efbe05075b62d1ccad4855b7f743e30/packages/flags/src/next/precompute.ts#L35-L76
- The documented Next.js pattern transports the code in a dynamic URL route and supports different groups for different pages: https://github.com/vercel/flags/blob/0a9cecde4efbe05075b62d1ccad4855b7f743e30/apps/docs/content/docs/frameworks/next/precompute.mdx#L121-L163

## Impact

An unauthenticated client who obtains any legitimate precompute code can replay it in another code-bearing route that uses the same `FLAGS_SECRET` and a compatible flag-group shape. The SDK accepts the signature while changing the semantic meaning of the signed bytes.

The demonstrated impact is unauthorized selection of an `internal-preview` application variant and disclosure of a synthetic canary. In a real application, the concrete consequence depends on what the alternate variant contains or changes: for example, unreleased content, an experimental workflow, or different pricing/checkout behavior. This report does not claim account takeover, Vercel platform compromise, or that feature flags should replace authorization checks.

## Additional information

### Root cause

The JWS payload is a compact list of values or option indexes. It contains no domain separator or digest of:

- the ordered flag keys;
- each flag's option values;
- the flag-group identity;
- the route or application context.

Therefore signature verification proves only that the byte sequence was produced with the same secret, not what those bytes were authorized to mean.

### Suggested remediation

Include a deterministic digest of the ordered flag definitions in the signed payload and verify it before decoding. The digest should cover at least each flag key and its ordered option values, with a versioned domain separator such as `flags-precompute-v2`. Reject legacy codes by default or require an explicit compatibility mode. Add tests proving a code from group A fails when decoded against group B, even when both groups use the same secret and have identical lengths.

## Affected URL

https://github.com/vercel/flags/blob/0a9cecde4efbe05075b62d1ccad4855b7f743e30/packages/flags/src/lib/serialization.ts#L18-L38

## Affected Version(s)

flags@4.4.0 (npm latest at reproduction time); the same implementation was present on upstream main at commit `65df9b7f20dc8eed939066fc8d19182882fde314`.
