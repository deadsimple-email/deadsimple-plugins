---
name: deadsimple-sdk
description: Write application code against the Dead Simple Email REST API using the Python, TypeScript, or Go SDK. Use when building an email feature into a codebase rather than driving an inbox conversationally, when a task needs something the MCP tools do not expose (attachments, drafts, filters, templates, custom domains, bulk inbox operations, API keys, workspaces), and when generating or reviewing integration code. Do not use for driving the connected MCP server; those tools live in send-email, check-inbox, manage-inboxes, and verification-codes.
---

# SDK integration

Three published SDKs, same API underneath. Reach for them when you are writing code that ships, or when you need a capability the fourteen MCP tools do not cover.

```bash
pip install deadsimple-email     # imports as `deadsimple`
npm install @deadsimple/email
go get github.com/deadsimple-email/deadsimple-go
```

Load `references/python.md`, `references/typescript.md`, or `references/go.md` for the language you are actually writing. Do not load more than one.

## Shape of the client

All three group the API into services on one client: `inboxes`, `messages`, `threads`, `drafts`, `webhooks`, `domains`, `api_keys`, `workspaces`. Python additionally ships `AsyncDeadSimple` with the same surface; Go takes a `context.Context` on every call.

```python
from deadsimple import DeadSimple
client = DeadSimple(os.environ["DSE_API_KEY"])
inbox = client.inboxes.create(display_name="Support Bot")
client.messages.send(inbox_id=inbox.inbox_id, to="user@example.com",
                     subject="Hello", text_body="Sent by an agent.")
```

```typescript
import { DeadSimple } from "@deadsimple/email";
const client = new DeadSimple(process.env.DSE_API_KEY!);
const inbox = await client.inboxes.create({ displayName: "Support Bot" });
await client.messages.send({ inboxId: inbox.inbox_id, to: "user@example.com",
                             subject: "Hello", textBody: "Sent by an agent." });
```

```go
client := deadsimple.New(os.Getenv("DSE_API_KEY"))
inbox, err := client.Inboxes.Create(ctx, &deadsimple.CreateInboxParams{DisplayName: "Support Bot"})
_, err = client.Messages.Send(ctx, inbox.InboxID, &deadsimple.SendMessageParams{
    To: []string{"user@example.com"}, Subject: "Hello", TextBody: "Sent by an agent."})
```

Python uses snake_case arguments; TypeScript uses camelCase options objects; Go uses typed `*Params` structs. Response fields are snake_case on the wire in all three.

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

## Verifying webhooks

Each SDK ships a helper that takes the raw body and the request headers, reads whichever signature header the delivery carried, and does the freshness check and constant-time compare:

- Python: `from deadsimple.webhooks import verify_request`
- TypeScript: `import { verifyRequest } from "@deadsimple/email/webhooks"`
- Go: `deadsimple.VerifyWebhookRequest(body, r.Header, secret, 0)`

Always verify the raw bytes, before parsing. See the `deadsimple-webhooks` skill.
