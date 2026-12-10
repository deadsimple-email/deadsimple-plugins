# Changelog

## 0.3.2

- **`send-email` knows about approval.** On an inbox whose owner requires approval, `send_email` and `reply_to_message` now save a draft and return `pending_approval` instead of failing. The skill tells the agent what that means: say it is waiting in the dashboard, and do not resend.

## 0.3.1

Documentation caught up with the server.

- **28 tools, not fourteen.** The README and the `deadsimple-mcp` skill listed the original fourteen. The hosted server has had attachment, calendar, scheduling, deletion and sign-in tools for a while; the list is now complete.
- **`check-inbox` no longer says attachments and the injection verdict are out of reach.** `read_attachment` and `get_attachment_download_url` are MCP tools, and the read tools return `injection_risk` and `injection_score`.
- **Waiting is resumable.** On the hosted server a wait tool returns within about 22 seconds. A timeout result carries a `since` value; calling again with it continues the wait and still returns mail that arrived in between. The `verification-codes` skill used to recommend 120 to 180 second waits, which the hosted endpoint could not serve.
- **The local install command was wrong.** It is `pip install "deadsimple-email[mcp]"`.
- **`verification-codes` frontmatter is valid YAML for strict parsers.** The description contained an unquoted colon; it is quoted now, so the skill uploads to claude.ai as well as loading in Claude Code.

## 0.3.0

ChatGPT and OpenAI dots.

- **Portable Agent Plugins package.** New root `plugin.json` in the [Agent Plugins 1.0.0](https://agent-plugins.org) format, with the ChatGPT listing metadata under `extensions.com.openai.interface`. It validates against the published schema.
- **Root `mcp.json` is now the portable config** (`$schema`, `"type": "streamable-http"`), because the portable manifest cannot name a path and ChatGPT discovers this file by location. The Cursor manifest now points at `.mcp.json`, the same `"type": "http"` file Claude Code, the Codex overlay and Open Plugins already used. Nothing changes for an installed client: same server, same URL, same OAuth.
- **New `dot-email` skill**, for always-on agents: give the agent its own inbox, run signups and sends under the dot's approval rules, and set up "when an email arrives" automations with MCP Events (`message.received`, `message.bounced`) instead of polling.
- **PNG icons.** `assets/icon.png` (512x512) and `assets/logo.png` (1024x1024), rendered from `assets/logo.svg`. ChatGPT and Codex listings expect PNG; the SVG stays for Cursor.
- **Validator** covers the portable manifest (closed key set, `$schema`, interface fields) and checks the two MCP files declare the same servers instead of requiring identical bytes.
- README: install steps for ChatGPT and dots.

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
