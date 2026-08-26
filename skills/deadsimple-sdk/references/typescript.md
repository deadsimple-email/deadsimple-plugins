# TypeScript SDK reference

```bash
npm install @deadsimple/email
```
```typescript
import { DeadSimple } from "@deadsimple/email";
```

TypeScript-first, zero dependencies, native `fetch` (Node 18+). Ships CJS and ESM.

## Client

```typescript
const client = new DeadSimple(process.env.DSE_API_KEY!);
```

Arguments are camelCase options objects. Response fields stay snake_case, because they come straight off the wire: `inbox.inbox_id`, `msg.from_email`, `result.message_id`.

## Inboxes

```typescript
await client.inboxes.create({ displayName: "Support Bot", tags: ["support"] });
await client.inboxes.list({ limit: 50 });
await client.inboxes.get(inboxId);
await client.inboxes.update(inboxId, { displayName: "Renamed" });
await client.inboxes.delete(inboxId);
```

## Messages

```typescript
await client.messages.send({ inboxId, to: "user@example.com", subject: "Hello",
                             textBody: "...", htmlBody: "...", cc: [], bcc: [] });
await client.messages.list(inboxId, { direction: "inbound", limit: 50 });
await client.messages.get(inboxId, messageId);
await client.messages.reply(inboxId, messageId, { textBody: "..." });
await client.messages.forward(inboxId, messageId, { to: ["a@b.com"], textBody: "..." });
await client.messages.waitFor(inboxId, { fromContains: "stripe.com", timeout: 120 });
```

Use `reply` rather than `send` with a `Re:` subject. It sets `In-Reply-To` and `References`.

## Threads, drafts, filters, templates

```typescript
await client.threads.list(inboxId, { limit: 50 });
await client.threads.get(inboxId, threadId);

await client.drafts.create(inboxId, { to: [...], subject: "...", textBody: "..." });
await client.drafts.send(inboxId, draftId);
await client.drafts.update(inboxId, draftId, { subject: "..." });
await client.drafts.delete(inboxId, draftId);

await client.filters.create(inboxId, {...});   // server-side inbox rules
await client.templates.create({ name: "receipt", subject: "...", textBody: "..." });
```

## Webhooks, domains, keys, workspaces

```typescript
await client.webhooks.create({ url: "https://app.example.com/hook", events: ["message.received"] });
await client.webhooks.list();
await client.webhooks.delete(webhookId);

await client.domains.add("mail.example.com");
await client.domains.verify(domainId);

await client.apiKeys.create({ name: "ci", permissions: [...] });
await client.workspaces.create({ name: "acme" });
```

## Patterns

**Idempotent send.** Pass `idempotencyKey` on every create and send so a retry cannot double-deliver.

```typescript
await client.messages.send({
  inboxId, to: user.email, subject: "Receipt", textBody: body,
  idempotencyKey: `receipt-${order.id}`,
});
```

**Typed error handling.** Failures throw. Catch narrowly and back off on 429 rather than retrying immediately.

```typescript
try {
  await client.messages.send({ ... });
} catch (err) {
  if (err instanceof Error && "status" in err && (err as any).status === 429) {
    await sleep(backoff());
  } else {
    throw err;
  }
}
```

**Signup flow.**

```typescript
const inbox = await client.inboxes.create({ displayName: `Signup: ${service}` });
await register(service, inbox.email);
const msg = await client.messages.waitFor(inbox.inbox_id, { fromContains: domain, timeout: 120 });
const code = msg?.extracted?.verification_code;
```

If `waitFor` times out, call `client.messages.list(inbox.inbox_id, { direction: "inbound" })` before retrying. `waitFor` only matches mail arriving after the call, so a fast provider can beat it.

**Webhook verification.** Pass the raw body and the headers. `verifyRequest` reads whichever signature header the delivery carried, checks freshness, and compares in constant time. It throws `WebhookVerificationError` with a `code`, so a handler can map it to a 401.

```typescript
import { verifyRequest } from "@deadsimple/email/webhooks";

app.post("/hooks/dse", (req, res) => {
  try {
    verifyRequest({ payload: req.rawBody, headers: req.headers, secret: signingSecret });
  } catch {
    return res.sendStatus(401);
  }
  res.sendStatus(200);          // return fast, queue the work
  void enqueue(req.rawBody);
});
```

`req.rawBody` matters: mount the body parser so it keeps the raw bytes (`express.json({ verify: (req, _res, buf) => { req.rawBody = buf; } })`). A parsed-and-restringified body will not verify. `verifyRequest` also accepts a fetch `Headers` object, for Hono, Next.js route handlers, and workers. See the `deadsimple-webhooks` skill.
