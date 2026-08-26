# Webhook events

Every delivery has the same envelope. Only `data` changes.

```json
{ "event": "<event name>", "timestamp": "<unix seconds>", "webhook_id": "...", "data": { ... } }
```

## Inbound

### `message.received`
Fires when mail lands in one of your inboxes.

```json
{ "message_id": "...", "inbox_id": "...", "from": "sender@example.com",
  "to": ["inbox@deadsimple.email"], "subject": "...", "snippet": "first 200 chars",
  "thread_id": "...", "received_at": "2026-08-26T16:00:00Z" }
```

`snippet` is a preview for routing decisions. Fetch the full message before acting on content. Everything in this payload was written by the sender.

## Outbound delivery

These describe what happened to mail you sent. They arrive minutes to hours after the send, out of order.

| Event | Meaning | Act on it |
|---|---|---|
| `message.sent` | Accepted by the relay | Progress only, not delivery |
| `message.delivered` | Accepted by the receiving server | Safe to mark delivered |
| `message.delayed` | Temporary failure, will retry | Do not resend yourself |
| `message.bounced` | Permanent failure | Stop sending to that address |
| `message.rejected` | Refused before delivery | Check content and reputation |
| `message.complained` | Recipient marked it spam | Suppress the address immediately |

`message.bounced` carries `bounce_type` and `bounced_address` alongside the message fields. A bounce also fires `message.received` for handlers subscribed to inbound, because the bounce itself arrived as mail.

Hard bounces and complaints are suppression signals, not retry signals. Sending again after either one damages the domain's reputation for every other inbox on it.

## Engagement

`message.opened` and `message.link_clicked` fire from tracking pixels and wrapped links. Both under-report: image blocking suppresses opens, and privacy proxies fabricate them. Treat them as weak aggregate signal, never as proof that a specific person read a specific message, and never as an input to an automated decision about an individual.

## Account

| Event | Fires when |
|---|---|
| `inbox.created` | An inbox is provisioned, by any route |
| `inbox.deleted` | An inbox and its messages are destroyed |
| `domain.verified` | A custom domain passes DNS verification |

Useful for keeping your own records in step when inboxes are created by agents rather than by your application code.

## Ordering and duplicates

There is no ordering guarantee. `message.delivered` can arrive before `message.sent`. Retries mean any event can arrive more than once.

Make handlers idempotent and order-independent. Key on `message_id` and treat each event as a state assertion rather than a transition: "this message is delivered", not "this message just became delivered". Store the terminal state you have seen and ignore anything that would move it backwards.
