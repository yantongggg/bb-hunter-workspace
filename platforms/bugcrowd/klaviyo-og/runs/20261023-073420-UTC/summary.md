# Owned Klaviyo scope probe

The Accounts Read key was entered in a hidden terminal prompt and was not saved. The own-account baseline matched the expected self-owned account ID. No raw response body was saved. An unexpected HTTP 200 stops the probe before body reading.

- credentials-list: GET `/api/api-keys` → HTTP 403
- own-customer-agent: GET `/api/customer-agents/{own-id}` → HTTP 403
- other-customer-agent: GET `/api/customer-agents/{other-id}` → HTTP 403
- agent-knowledge: GET `/api/agent-knowledge?page%5Bsize%5D=1` → HTTP 403
