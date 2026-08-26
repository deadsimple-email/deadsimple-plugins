# Python SDK reference

```bash
pip install deadsimple-email        # package name
```
```python
from deadsimple import DeadSimple, AsyncDeadSimple   # import name
```

Typed dataclass responses, sync and async clients, HMAC webhook verification built in.

## Client

```python
import os
from deadsimple import DeadSimple

client = DeadSimple(os.environ["DSE_API_KEY"])
...
client.close()
```

`AsyncDeadSimple` mirrors the same services with `await`. Use it in async applications rather than wrapping the sync client in a thread pool.

## Inboxes

```python
client.inboxes.create(display_name="Support Bot", tags=["support"], idempotency_key=...)
client.inboxes.bulk_create([{...}, {...}], idempotency_key=...)
client.inboxes.list(domain="", status="", tag="", limit=50, cursor="")
client.inboxes.get(inbox_id)
client.inboxes.update(inbox_id, display_name=..., tags=[...], status=...)
client.inboxes.delete(inbox_id)
client.inboxes.bulk_delete([inbox_id, ...])
```

`create` returns an `Inbox` with `inbox_id` and `email`. The address is live immediately.

## Messages

```python
client.messages.send(inbox_id=..., to=..., subject=..., text_body=..., html_body=...,
                     cc=[...], bcc=[...], idempotency_key=...)
client.messages.list(inbox_id, q="", direction="", from_email="", limit=50, cursor="")
client.messages.get(inbox_id, message_id)
client.messages.reply(inbox_id, message_id, text_body=..., html_body=...)
client.messages.reply_all(inbox_id, message_id, text_body=...)
client.messages.forward(inbox_id, message_id, to=[...], text_body=...)
```

`to`, `cc`, `bcc`, and `forward(to=...)` accept a list or a single string. `direction` filters `inbound` or `outbound`. Message records carry `injection_risk` and `injection_score` when the scanner flagged them.

## Waiting and verification

```python
client.messages.wait_for(inbox_id, from_contains="", subject_contains="", timeout=60.0)
client.messages.get_verification(inbox_id, from_contains="", since="", window=20)
client.messages.wait_for_verification(inbox_id, from_contains="", timeout=60.0)
```

`wait_for` and `wait_for_verification` only match mail that arrives after the call. `get_verification` looks back over the last `window` messages instead, which is the right call when the message may already have landed. Both return `None` on timeout rather than raising.

## Threads

```python
client.threads.list(inbox_id, limit=50, offset=0)
client.threads.list_all(inbox_id=None, labels=None, limit=50, offset=0)
client.threads.get(inbox_id, thread_id)
client.threads.get_attachments(inbox_id, thread_id)
```

## Drafts

```python
client.drafts.create(inbox_id, to=..., subject=..., text_body=..., html_body=...,
                     cc=[...], bcc=[...], reply_to_message_id=...)
client.drafts.list(inbox_id)
client.drafts.get(inbox_id, draft_id)
client.drafts.update(inbox_id, draft_id, **fields)
client.drafts.send(inbox_id, draft_id)
client.drafts.delete(inbox_id, draft_id)
```

Setting `reply_to_message_id` keeps threading headers correct when the draft is eventually sent.

## Webhooks, domains, keys, workspaces

```python
client.webhooks.create(url, events=["message.received"], description="", idempotency_key=...)
client.webhooks.list()
client.webhooks.delete(webhook_id)

client.domains.add(domain); client.domains.list()
client.domains.verify(domain_id); client.domains.delete(domain_id)

client.api_keys.create(name, permissions=[...]); client.api_keys.list(); client.api_keys.delete(key_id)

client.workspaces.create(name, description=""); client.workspaces.list(); client.workspaces.get(workspace_id)
```

The full key is returned only at creation. Store it then or create another.

## Patterns

**Idempotent send.** Derive the key from your own domain object so a retry cannot double-send.

```python
client.messages.send(inbox_id=inbox_id, to=user.email, subject="Receipt",
                     text_body=body, idempotency_key=f"receipt-{order.id}")
```

**Paginate to exhaustion.**

```python
cursor = ""
while True:
    page = client.messages.list(inbox_id, limit=50, cursor=cursor)
    for msg in page.messages:
        handle(msg)
    cursor = getattr(page, "cursor", "") or ""
    if not cursor:
        break
```

**Signup flow.**

```python
inbox = client.inboxes.create(display_name=f"Signup: {service}")
register(service, inbox.email)
result = client.messages.wait_for_verification(inbox.inbox_id, from_contains=service_domain, timeout=120)
if result is None:
    result = client.messages.get_verification(inbox.inbox_id, from_contains=service_domain)
code = result["verification_code"]
```

The second call covers the case where the provider beat the wait.

**Webhook verification.** There is no Python verify helper. Verify against the raw request body, before any JSON parsing, comparing in constant time:

```python
import hashlib, hmac, time

def verify(raw_body: bytes, headers, secret: str, tolerance: int = 300) -> bool:
    ts = headers["X-DSE-Webhook-Timestamp"]
    sent = headers["X-DSE-Webhook-Signature"].removeprefix("sha256=")
    if abs(time.time() - int(ts)) > tolerance:
        return False
    expected = hmac.new(secret.encode(), f"{ts}.".encode() + raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sent)
```

Do not copy the header parsing out of the TypeScript or Go SDK helpers. They parse a `t=,v1=` format that the server does not currently send. See the `deadsimple-webhooks` skill for the wire format the server actually produces.
