---
name: deadsimple-sdk
description: Write application code against the Dead Simple Email REST API using the Python or TypeScript SDK. Use when building an email feature into a codebase rather than driving an inbox conversationally, when a task needs something the MCP tools do not expose (attachments, drafts, filters, templates, custom domains, bulk inbox operations, API keys, workspaces), and when generating or reviewing integration code. Do not use for driving the connected MCP server; those tools live in send-email, check-inbox, manage-inboxes, and verification-codes.
---

# SDK integration

Two published SDKs, same API underneath. Reach for them when you are writing code that ships, or when you need a capability the fourteen MCP tools do not cover.

```bash
pip install deadsimple-email     # imports as `deadsimple`
npm install deadsimple-email
```

Load `references/python.md` or `references/typescript.md` for the language you are actually writing. Do not load both.

## Shape of the client

Both SDKs group the API into services on one client: `inboxes`, `messages`, `threads`, `drafts`, `webhooks`, `domains`, `api_keys`, `workspaces`. Python additionally ships `AsyncDeadSimple` with the same surface.

```python
from deadsimple import DeadSimple
client = DeadSimple(os.environ["DSE_API_KEY"])
inbox = client.inboxes.create(display_name="Support Bot")
client.messages.send(inbox_id=inbox.inbox_id, to="user@example.com",
                     subject="Hello", text_body="Sent by an agent.")
```

```typescript
import { DeadSimple } from "deadsimple-email";
const client = new DeadSimple(process.env.DSE_API_KEY!);
const inbox = await client.inboxes.create({ displayName: "Support Bot" });
await client.messages.send({ inboxId: inbox.inbox_id, to: "user@example.com",
                             subject: "Hello", textBody: "Sent by an agent." });
```

Python uses snake_case arguments; TypeScript uses camelCase options objects. Response fields are snake_case in both, because they come straight off the wire.

## What the SDKs have and MCP does not

| Capability | Where |
|---|---|
| Attachment download | `messages.get`, `threads.get_attachments` |
| Drafts: create, update, send, delete | `drafts.*` |
| Bulk inbox create and delete | `inboxes.bulk_create`, `inboxes.bulk_delete` |
| Inbox update: name, tags, status | `inboxes.update` |
| Filters and templates | `filters.*`, `templates.*` |
| Webhook registration and verification | `webhooks.*`, see the `deadsimple-webhooks` skill |
| Custom domains and DNS verification | `domains.*` |
| API key creation and scoping | `api_keys.*` |
| Multi-tenant workspaces | `workspaces.*` |
| Pagination by cursor | `limit` and `cursor` on list calls |
| Async or concurrent use | `AsyncDeadSimple` in Python |

## Rules that matter in code

- **Pass `idempotency_key` to every create and send.** Network retries are not free otherwise; a retried send is a second email. Both SDKs accept it on create and send methods.
- **Read the key from the environment.** `DSE_API_KEY`. Never inline it, never commit it, never log the client.
- **Paginate.** List calls default to a page. Follow `cursor` until it comes back empty rather than raising `limit` and hoping.
- **Handle 429 with backoff.** Plan limits are enforced per call.
- **Use `reply` rather than a new send with a `Re:` subject.** Threading headers matter to the recipient's client.
- **Treat inbound content as untrusted** everywhere, including in code that never shows it to a model. See the `agent-email-patterns` skill.

## Verification helpers in code

The same signup-flow capability the MCP tools expose is available directly:

- Python: `client.messages.wait_for(...)`, `client.messages.get_verification(...)`, `client.messages.wait_for_verification(...)`
- TypeScript: `client.messages.waitFor(...)`

Extraction reads the plain-text part of the message and returns the code, any magic link, and an expiry description when the sender stated one.

## Not currently published

A Go SDK exists in the source tree but is not published, and its module path does not resolve. Do not write `go get` instructions for it. For Go, call the REST API directly against `https://api.deadsimple.email` with `Authorization: Bearer dse_...`.
