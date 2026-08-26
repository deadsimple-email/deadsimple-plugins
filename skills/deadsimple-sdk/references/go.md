# Go SDK reference

```bash
go get github.com/deadsimple-email/deadsimple-go
```
```go
import deadsimple "github.com/deadsimple-email/deadsimple-go"
```

Typed structs, `context.Context` on every call, standard library only.

## Client

```go
client := deadsimple.New(os.Getenv("DSE_API_KEY"))

client := deadsimple.New(apiKey,
    deadsimple.WithBaseURL("https://api.deadsimple.email"),
    deadsimple.WithHTTPClient(&http.Client{Timeout: 30 * time.Second}),
    deadsimple.WithTimeout(30*time.Second),
)
```

Services on the client: `Inboxes`, `Messages`, `Threads`, `Drafts`, `Templates`, `Filters`, `Webhooks`, `Domains`, `ApiKeys`, `Workspaces`, `Contacts`, `Suppressions`, `Events`, `Usage`.

## Inboxes and messages

```go
ctx := context.Background()

inbox, err := client.Inboxes.Create(ctx, &deadsimple.CreateInboxParams{DisplayName: "Support Bot"})
list, err := client.Inboxes.List(ctx, &deadsimple.ListInboxesParams{Limit: 50})
err = client.Inboxes.Delete(ctx, inboxID)

result, err := client.Messages.Send(ctx, inbox.InboxID, &deadsimple.SendMessageParams{
    To:       []string{"user@example.com"},
    Subject:  "Hello",
    TextBody: "Sent by an agent.",
})
msgs, err := client.Messages.List(ctx, inboxID, &deadsimple.ListMessagesParams{Limit: 50})
msg, err := client.Messages.Get(ctx, inboxID, messageID)
_, err = client.Messages.Reply(ctx, inboxID, messageID, &deadsimple.ReplyParams{TextBody: "Thanks."})
_, err = client.Messages.ReplyAll(ctx, inboxID, messageID, &deadsimple.ReplyParams{TextBody: "Thanks."})
_, err = client.Messages.Forward(ctx, inboxID, messageID, &deadsimple.ForwardParams{To: []string{"b@example.com"}})
```

Use `Reply` rather than a fresh `Send` with a `Re:` subject. It sets the threading headers.

Message structs carry `InjectionRisk` and `InjectionScore` when the scanner flagged the message. Treat them as a signal, never as permission; the rules in the `agent-email-patterns` skill hold regardless of score.

## Threads and bulk

```go
threads, err := client.Threads.List(ctx, inboxID, 50, 0)
thread, err  := client.Threads.Get(ctx, inboxID, threadID)
files, err   := client.Threads.GetAttachments(ctx, inboxID, threadID)

bulk, err := client.Inboxes.BulkCreate(ctx, []deadsimple.CreateInboxParams{{...}, {...}}, idempotencyKey)
```

## Webhooks

```go
wh, err := client.Webhooks.Create(ctx, &deadsimple.CreateWebhookParams{
    URL:    "https://app.example.com/hooks/dse",
    Events: []string{"message.received"},
})
```

Verify every delivery against the raw body, before decoding it:

```go
func handler(w http.ResponseWriter, r *http.Request) {
    body, err := io.ReadAll(r.Body)
    if err != nil {
        http.Error(w, "bad request", http.StatusBadRequest)
        return
    }
    if err := deadsimple.VerifyWebhookRequest(body, r.Header, signingSecret, 0); err != nil {
        http.Error(w, "bad signature", http.StatusUnauthorized)
        return
    }

    w.WriteHeader(http.StatusOK)   // return fast
    go process(body)               // then do the work
}
```

`VerifyWebhookRequest` reads whichever signature header is present and handles freshness and constant-time comparison. Pass `0` for the default 300-second replay tolerance. `VerifyWebhookSignature` is the lower-level form when you already have the header value; for the `sha256=` encoding, pass the `X-DSE-Webhook-Timestamp` value as its trailing argument.

Decoding the body before verifying is the most common way to get this wrong. `http.Request.Body` is a stream: read it once, verify those bytes, then unmarshal them.

## Errors

Calls return `*deadsimple.Error`, carrying `Message`, `Code`, and `StatusCode`. Predicates cover the common cases: `IsRateLimit`, `IsNotFound`, `IsValidation`, `IsAuth`. Back off on 429 rather than looping.

```go
inbox, err := client.Inboxes.Get(ctx, inboxID)
if err != nil {
    switch {
    case deadsimple.IsRateLimit(err):
        time.Sleep(backoff())
    case deadsimple.IsNotFound(err):
        return nil          // already gone
    }
    return err
}
```

## Patterns

**Idempotent send.** Derive the key from your own domain object so a retry cannot double-deliver.

```go
_, err := client.Messages.Send(ctx, inboxID, &deadsimple.SendMessageParams{
    To:             []string{user.Email},
    Subject:        "Receipt",
    TextBody:       body,
    IdempotencyKey: fmt.Sprintf("receipt-%s", order.ID),
})
```

**Context deadlines.** Every call takes a context. Give long-running work a real deadline rather than relying on the client timeout alone.

```go
ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
defer cancel()
```
