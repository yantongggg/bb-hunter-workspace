# Visual evidence and human review

A finding on a real program (bugcrowd, yeswehack, hackerone) cannot be confirmed without a verified screenshot or recording. The local `lab` platform is exempt because automated evaluation has no browser.

## Flow

1. Capture each reproduction step, redact tokens, cookies and PII, then attach it:
   `python3 tools/bbctl.py visual add --platform P --target T --hypothesis H-001 --file shot.png --step "step 2: B reads A's order" --redacted-reviewed`
2. `bbctl finding confirm ...` refuses with `visual_evidence` in `gate.missing` until a capture exists and every capture still matches its recorded SHA-256. A refusal does not change the hypothesis status.
3. A confirmed finding enters the review queue (`review.status = pending`) and sends an ntfy notification.
4. `bbctl finding serve` shows pending findings with their captures, the preflight result and Accept / Drop buttons.
5. Accept re-runs `bbctl finding preflight`: gate intact, scope recorded, captures verified and redacted, no credential patterns in the report. Drop is always allowed.

Accept records the decision in the finding JSON. It never submits to a platform.

## Capture rules

png, jpg, mp4, mov or webm; content must match the extension; screenshots at least 2KB (PNG at least 320x200); recordings at least 20KB and, when `ffprobe` is installed, at least 2 seconds. Captures are stored under `research/visual/`, which is git-ignored.

## ntfy

Set `BB_NTFY_TOPIC` (and `BB_NTFY_SERVER` for a self-hosted server; the default is the public https://ntfy.sh). Set `BB_REVIEW_URL` to the dashboard address so the notification opens it. The message contains only the finding ID. Never put program names or details in it.

## Dashboard access

It binds to 127.0.0.1:8765 and needs a token (`~/Library/Application Support/BB Hunter/review/token`, mode 0600), sent once as `?token=` and then kept in an HttpOnly cookie. POST requires the cookie and a same-origin `Origin`. To reach it from a phone, expose it over a private network such as Tailscale with `--host` and `--allow-host`; do not bind it to a public interface.
