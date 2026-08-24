# Dead Simple Email Plugins

Official plugin for [Dead Simple Email](https://deadsimple.email) — the email API for AI agents. Installing it gives your agent 14 email tools over one hosted MCP server: agent-owned inboxes, send, reply with real threading, forward, thread reading, waiting on expected mail, and OTP / magic-link extraction for signup flows.

No local server to run. The plugin points at the hosted endpoint `https://api.deadsimple.email/mcp` and authenticates with your API key.

## Get an API key

Sign up free at [app.deadsimple.email](https://app.deadsimple.email/signup) (5 inboxes, 5,000 emails/month, no card), then create a key under **Settings → API Keys**. Keys start with `dse_`.

## Install

### Cursor / Grok Bot (plugin browser)

Install from the marketplace listing and paste your `DSE_API_KEY` when prompted (Plugins → Configure).

### Grok Build CLI

```bash
grok mcp add deadsimple https://api.deadsimple.email/mcp \
  --transport http \
  --header "Authorization: Bearer dse_your_api_key"

grok mcp doctor deadsimple   # handshake OK, 14 tools discovered
```

### Claude Code

```bash
claude mcp add --transport http deadsimple https://api.deadsimple.email/mcp \
  --header "Authorization: Bearer dse_your_api_key"
```

### Any other MCP client

Point a Streamable HTTP client at `https://api.deadsimple.email/mcp` with the header `Authorization: Bearer dse_your_api_key`. Local stdio is also available: `pip install "deadsimple[mcp]"` then `python -m deadsimple.mcp` with `DSE_API_KEY` set.

### OAuth (no key paste)

Clients that support MCP OAuth (Claude, Cursor, grok.com connectors) can connect with no credentials at all: add the server URL, and the 401 challenge walks the client through discovery, dynamic registration, and a consent screen on app.deadsimple.email. Tokens are scoped to inbox and message operations, with no billing or account-admin access.

## The 14 tools

| Tool | What it does |
|---|---|
| `create_inbox` | Provision an inbox, returns its address |
| `list_inboxes` | Enumerate inboxes |
| `send_email` | Send a new message |
| `read_messages` | List recent messages with snippets |
| `read_message` | Fetch a full message body |
| `reply_to_message` | Reply with correct threading headers |
| `forward_message` | Forward to new recipients |
| `wait_for_email` | Block until a matching message arrives |
| `get_verification_code` | Extract an OTP from incoming mail |
| `get_verification_link` | Extract a confirmation / magic link |
| `list_threads` | List conversation threads |
| `read_thread` | Read every message in a thread |
| `delete_inbox` | Destroy an inbox and its messages |
| `get_usage` | Plan limits and current consumption |

## Skills

The plugin ships three skills that teach the agent safe, effective email workflows:

- **check-inbox** — reading, searching, triage, and verification-code extraction
- **send-email** — sending, threaded replies, forwarding, and authorization rules
- **manage-inboxes** — inbox lifecycle, per-job inbox patterns, plan awareness

## Docs

- [API reference](https://deadsimple.email/api-reference.html)
- [MCP integration](https://deadsimple.email/integrations/mcp.html)
- [Grok & Grok Bot integration](https://deadsimple.email/integrations/grok.html)
- [All integrations](https://deadsimple.email/integrations/)

## License

MIT
