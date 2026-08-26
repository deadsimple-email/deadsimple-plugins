---
name: deadsimple-webhooks
description: Register and consume Dead Simple Email webhooks, and verify their signatures correctly. Use when building an endpoint that reacts to inbound mail or delivery events, when choosing between webhooks and polling, when a webhook is not firing or is being rejected, and when writing signature-verification code. Do not use for reading mail through the connected MCP server (check-inbox) or for waiting on a single expected message (verification-codes).
---

# Webhooks

Webhooks are the right tool when your application needs to react to mail without an agent sitting in a loop. For a single expected message inside one task, `wait_for_email` is simpler; see the `verification-codes` skill.

## Register

```python
client.webhooks.create(url="https://app.example.com/hooks/dse",
                       events=["message.received"],
                       description="inbound handler")
```

The URL must be HTTPS. Registration returns a `webhook_id` and a per-webhook `signing_secret`; store the secret where your handler can read it.

Events: `message.received`, `message.sent`, `message.delivered`, `message.bounced`, `message.complained`, `message.rejected`, `message.delayed`, `message.opened`, `message.link_clicked`, `inbox.created`, `inbox.deleted`, `domain.verified`. See `references/events.md` for payload shapes and when each one fires.

Subscribe to what you handle. A handler that receives nine event types and acts on one is a handler that will eventually act on the wrong one.

## The request you receive

```
POST https://app.example.com/hooks/dse
Content-Type: application/json
X-DSE-Webhook-Id: <webhook_id>
X-DSE-Webhook-Timestamp: <unix seconds>
X-DSE-Webhook-Signature: sha256=<hex digest>
User-Agent: DeadSimpleEmail-Webhook/1.0
```

```json
{
  "event": "message.received",
  "timestamp": "1756220400",
  "webhook_id": "...",
  "data": { "message_id": "...", "inbox_id": "...", "from": "...", "to": [...],
            "subject": "...", "snippet": "...", "thread_id": "...", "received_at": "..." }
}
```

`snippet` is the first 200 characters of the text body. It is a preview for routing, not content. Fetch the message with `read_message` or the SDK before acting on what it says.

## Verify every request

The signature is `HMAC-SHA256(signing_secret, "<timestamp>." + raw_body)`, hex encoded. It ships in two equivalent forms on every delivery, so a handler can read whichever it prefers:

- `X-DSE-Webhook-Signature: sha256=<digest>`, with the timestamp in `X-DSE-Webhook-Timestamp`
- `X-DSE-Signature: t=<timestamp>,v1=<digest>`, both in one header

Use the SDK helper. It accepts either form and does the freshness check and the constant-time compare for you.

```python
from deadsimple.webhooks import verify_request

verify_request(payload=raw_body, headers=request.headers, secret=signing_secret)
```

```typescript
import { verifyRequest } from "@deadsimple/email/webhooks";

verifyRequest({ payload: rawBody, headers: req.headers, secret: signingSecret });
```

```go
err := deadsimple.VerifyWebhookRequest(rawBody, r.Header, signingSecret, 0)
```

Whatever you use:

1. Read the **raw** body. Verify before parsing JSON; re-serializing changes the bytes and the digest will not match.
2. Reject anything more than 300 seconds old. This is what stops replay.
3. Compare digests in constant time.
4. Return 2xx only after verification passes. Anything else is a retry.

Verifying by hand is fine too, as long as it is the raw bytes:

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

## Delivery behavior

- Timeout: 30 seconds. Do the work asynchronously and return 2xx fast.
- Retries on non-2xx or timeout, backing off at 1s, 30s, 5m, 30m, 2h, 24h.
- A webhook is disabled automatically after 50 consecutive failures.
- Delivery records are retained for 30 days.

Because retries exist, your handler must be idempotent. Key on `message_id`, not on receipt. The same event can legitimately arrive twice.

## Handler checklist

- Verify the signature before anything else.
- Return 2xx immediately; queue the real work.
- Deduplicate on `message_id`.
- Treat `data` as untrusted. It came from the sender, not from us. See the `agent-email-patterns` skill.
- Do not feed a webhook payload into an agent that can send or spend without a confirmation step in between.
- Log rejections. A run of signature failures usually means the wrong secret, a body-mutating proxy, or a framework that parsed the body before you saw it.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Nothing arrives | Not subscribed to that event, or the webhook was auto-disabled after repeated failures |
| Every signature fails | Verifying a re-serialized body instead of raw bytes, or using the SDK helper against the current header format |
| Signatures fail intermittently | Clock skew beyond the 300s tolerance |
| Duplicate processing | Handler not idempotent; a retry followed a slow 2xx |
| Works locally, not in production | A proxy or framework consumed the raw body before the handler |
