---
name: manage-inboxes
description: Create, list, and delete Dead Simple Email inboxes and check plan usage through the connected MCP server. Use when the agent needs its own email address, when setting up per-task or per-customer inboxes, or when asked about plan limits and consumption. Do not use for reading mail (check-inbox) or sending (send-email).
---

# Manage Inboxes

## Inbox lifecycle

1. `create_inbox` provisions a new inbox and returns its `inbox_id` and email address. Pass a `display_name` that describes its purpose ("Support", "Signup Bot") and optional comma-separated `tags`. The address is live immediately — SPF, DKIM, and DMARC are already configured on the domain.
2. `list_inboxes` enumerates existing inboxes. Check it before creating: reuse an inbox that already serves the purpose instead of accumulating duplicates.
3. `delete_inbox` destroys an inbox and all of its messages permanently. Confirm with the user before deleting anything that might hold mail they care about; there is no undo.

## Patterns

- **One inbox per job.** A signup-verification flow, a support queue, and a notification sender should be separate inboxes so they can be audited and torn down independently.
- **Throwaway inboxes** for one-shot verification flows: create, extract the code with the `check-inbox` skill, then delete.
- **Custom domains** are configured in the dashboard (app.deadsimple.email), not through MCP tools. Once a domain is verified, new inboxes can use it.

## Plan awareness

`get_usage` reports the current plan, inbox count, email volume, and limits. Call it before bulk operations. Free tier: 5 inboxes and 5,000 emails/month. Paid: $5/mo for 15 inboxes, $29/mo for 100, $99/mo for 500, with overages billed per extra inbox and per 1,000 extra emails.
