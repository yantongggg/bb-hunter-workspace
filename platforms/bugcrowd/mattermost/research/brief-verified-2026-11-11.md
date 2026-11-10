# Bugcrowd Brief Verification — 2026-11-11

Performed by: BB Hunter loop session  
Brief URL: https://bugcrowd.com/engagements/mattermost-mbb-public  
Last updated: 04 Sep 2026 15:33:01 GMT+0  

## H-002 Gate Status: CLEARED

Verification results for H-002 (CPA WebSocket guest visibility bypass):

1. **Enterprise-only exclusion?** Not listed. CPA is not in the brief's exclusion list.
2. **Guest accounts excluded?** No. Brief explicitly lists Guest as a valid role.
3. **Known issue?** NOT present. Known issues list includes "cross-team isolation" but H-002 is cross-user visibility via WebSocket, not cross-team messaging.
4. **Cloud instance in-scope?** YES: `https://bugcrowd-*your-own-instance*.cloud.mattermost.com/` is listed as in-scope.
5. **Is CPA available on cloud?** YES. Cloud instances include Enterprise features.
6. **Duplicate risk?** No public advisory found for `cpa_values_updated` WebSocket event bypass.

**Recommendation: H-002 is eligible for submission.** 

Suggested priority by brief payout: P2 ($750) based on CVSS 5.7, but P3 ($300) is the conservative estimate if Mattermost considers this "public attributes only." Either outcome is positive.

## H-001 Gate Status: PENDING CVE CHECK

H-001 (card edit-history integration disclosure):
- CVE-2026-19621 covers "deletion WebSocket and thread-response paths" 
- H-001 affects the edit-history path in v11.10.1 (listed as a fixed release for CVE)
- Brief states N-Day policy: "in scope after 14 days" — CVE is public, so if this is a distinct path, it's eligible
- **Need to verify**: Does CVE-2026-19621 cover the edit-history path, or only deletion + thread-response?

## Submission next steps for H-002

1. Create a cloud Mattermost instance: https://customers.mattermost.com/cloud/signup  
   (use @bugcrowdninja.com email)
2. Install the Mattermost Enterprise plugin to enable CPA
3. Reproduce the bug on the cloud instance (or submit with localhost evidence + source references)
4. Use POC ZIP: `artifacts/mattermost-cpa-websocket-guest-visibility-poc.zip`
5. Submit via: https://bugcrowd.com/engagements/mattermost-mbb-public

**Human review and submission required — this was not and must not be submitted automatically.**
