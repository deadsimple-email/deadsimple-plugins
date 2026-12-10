---
name: deadsimple-mcp
description: Connect, authenticate, and troubleshoot the Dead Simple Email MCP server. Use when the email tools are missing or greyed out, when a call returns 401 or 403, when deciding between OAuth and an API key, when adding the server to a client that this plugin does not cover, or when running the local stdio server instead of the hosted one. Do not use for the behavior of individual tools; those live in send-email, check-inbox, manage-inboxes, and verification-codes.
---

# MCP setup and troubleshooting

The hosted server is `https://api.deadsimple.email/mcp`, Streamable HTTP, stateless, authenticated per request. There is nothing to install and nothing to keep running.

## Two ways to authenticate

**OAuth 2.1, no credential to paste.** This is what the plugin ships with, and what a client gets when it adds the server URL with no headers. The server answers an unauthenticated request with `401` and a `WWW-Authenticate` header pointing at its protected-resource metadata. The client discovers the authorization server, registers itself dynamically, and opens a consent screen at `app.deadsimple.email/oauth/consent`. Approving it mints a token scoped to inbox and message operations only.

- Access tokens last 7 days; refresh tokens last 90 days and rotate on use.
- Tokens carry no access to billing, plan changes, team management, or API-key administration.
- Revoke at any time from the dashboard, or at `https://api.deadsimple.email/oauth/revoke`.
- A revoked or expired token gets a `401` with a fresh challenge, so a well-behaved client re-authorizes on its own.

**API key.** For clients without OAuth support, headless jobs, and CI. Send `Authorization: Bearer dse_...`. Keys are created under Settings, API Keys at app.deadsimple.email and can be scoped by permission.

```json
{
  "mcpServers": {
    "deadsimple": {
      "type": "http",
      "url": "https://api.deadsimple.email/mcp",
      "headers": { "Authorization": "Bearer dse_your_api_key" }
    }
  }
}
```

Never commit a key. Read it from the environment, and prefer OAuth wherever the client supports it.

## Local stdio server

For a fully local setup, or when an environment cannot reach the hosted endpoint:

```bash
pip install "deadsimple-email[mcp]"
DSE_API_KEY=dse_your_api_key python -m deadsimple.mcp
```

The tool surface is identical to the hosted server. The local server requires an API key; it does not do OAuth.

## Adding the server to other clients

```bash
# Claude Code
claude mcp add --transport http deadsimple https://api.deadsimple.email/mcp

# Grok Build CLI
grok mcp add deadsimple https://api.deadsimple.email/mcp --transport http
grok mcp doctor deadsimple
```

Any Streamable HTTP MCP client works. Point it at the URL and let the 401 challenge start the OAuth flow, or set the `Authorization` header if the client cannot do OAuth.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| No email tools in the picker | Server not connected, or the client has not restarted | Restart the client, then check its MCP panel for the server's status |
| `401 unauthorized` on every call | No credential, or an expired or revoked token | Re-run the OAuth consent, or check that the key is still active in the dashboard |
| `401` right after it worked | Access token past 7 days and refresh failed | Reconnect the server; the client re-registers and re-consents |
| `403` on some calls only | OAuth token used for an account-admin operation | Not reachable over OAuth by design. Use an API key with the right permission |
| `429` | Plan rate limit | Call `get_usage`, slow down, or upgrade |
| Tools listed but every call fails | Key pasted with whitespace or quotes | Re-copy the key. It starts with `dse_` and has no spaces |
| Works in one client, not another | The other client lacks OAuth or Streamable HTTP support | Use the API-key header form, or the local stdio server |

To check the endpoint itself, an unauthenticated request should return `401` with a `WWW-Authenticate: Bearer resource_metadata=...` header. If it returns anything else, the problem is between you and the endpoint, not the credential.

## Tool surface

28 tools: `create_inbox`, `list_inboxes`, `list_domains`, `delete_inbox`, `send_email`, `reply_to_message`, `forward_message`, `read_messages`, `read_message`, `list_threads`, `read_thread`, `delete_message`, `delete_thread`, `wait_for_email`, `get_verification_code`, `get_verification_link`, `read_attachment`, `get_attachment_download_url`, `create_attachment_upload`, `list_scheduled_emails`, `cancel_scheduled_email`, `send_calendar_invite`, `cancel_calendar_invite`, `create_calendar_event`, `list_calendar_events`, `get_calendar_feed`, `sign_in_with_inbox`, `get_usage`.

Drafts, filters, templates, webhooks, guardrails, custom-domain setup, bulk inbox operations, and workspaces are REST and SDK features rather than MCP tools. See the `deadsimple-sdk` skill.
