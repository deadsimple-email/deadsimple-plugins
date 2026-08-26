# Changelog

## 0.2.1

Both problems the 0.2.0 docs flagged as open are now fixed upstream, so the docs describe a working system instead of a workaround.

- **Webhook signatures verify.** The API now sends `X-DSE-Signature: t=<unix>,v1=<hex>` alongside the existing `X-DSE-Webhook-Signature` and `X-DSE-Webhook-Timestamp` headers. Same HMAC, same signed content, two encodings. Every SDK helper already in the field verifies real deliveries as a result. The hand-rolled verification snippets are replaced with `verify_request` / `verifyRequest` / `VerifyWebhookRequest`, each of which reads whichever header is present.
- **The Go SDK is published.** `go get github.com/deadsimple-email/deadsimple-go` (v0.1.0). Adds `references/go.md`; every snippet in it compiles against the published module.
- Corrected a wrong claim in `references/python.md`: the Python SDK does ship a verification helper, and always did.

## 0.2.0

Marketplace-ready release.

**Cursor manifest**
- Added `displayName`, `category`, `tags`, and `minClientVersions`, matching the shape official third-party plugins use.
- Removed the malformed `variables` block. It used a flat map where Cursor expects a JSON Schema object, and it forced an API-key paste that is no longer needed.
- Points at `mcp.json` at the repo root, the location Cursor's own plugins use.

**Authentication**
- OAuth by default on every host. The MCP config carries no credential, so an unauthenticated request gets a `401` challenge and the client walks the user through consent. Nothing to paste.
- API-key configuration is still documented for clients without OAuth support, headless jobs, and CI.

**Skills: 3 to 8**
- New `verification-codes`: signup, 2FA, and password-reset flows end to end, including the race where a fast provider beats `wait_for_email`.
- New `agent-email-patterns`, with `references/threat-model.md` and `references/topologies.md`.
- New `deadsimple-mcp`: connection and auth troubleshooting.
- New `deadsimple-sdk`, with `references/python.md` and `references/typescript.md`.
- New `deadsimple-webhooks`, with `references/events.md`.
- `send-email` gained an explicit authorization matrix and correct guidance for the missing-draft-tool case.
- `check-inbox` gained the `body` versus `full_body` distinction and honest scope on injection scoring.
- `manage-inboxes` gained deletion consequences, isolation patterns, and the current plan table.

**Also**
- Added a Codex manifest with the full `interface` block.
- Added `scripts/validate_plugin.py` and a CI workflow that runs it.
- Documented the webhook signature format the server actually sends, and the mismatch with the TypeScript and Go SDK helpers.
- Documented that the Go SDK is unpublished, rather than implying `go get` works.

## 0.1.0

Initial release: hosted MCP server, three skills, manifests for Cursor, Claude Code, and Open Plugins.
