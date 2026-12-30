---
name: manage-inboxes
description: Create, list, and delete Dead Simple Email inboxes and check plan usage through the connected MCP server. Use when the agent needs an email address of its own, when setting up per-task, per-customer, or per-environment inboxes, when cleaning up inboxes that are no longer needed, and when asked about plan limits or current consumption. Do not use for reading mail (check-inbox), sending (send-email), or signup flows (verification-codes).
---

# Manage Inboxes

## Lifecycle

- `create_inbox(display_name, tags)` provisions an inbox and returns its `inbox_id` and address. The address is live on return, with SPF, DKIM, and DMARC already in place on the domain. Give it a `display_name` that says what it is for ("Support queue", "Signup: Linear") and comma-separated `tags` for grouping.
- `list_inboxes(limit)` enumerates what already exists. Check it before creating. Reusing the inbox that already serves a purpose beats accumulating near-duplicates that nobody can tell apart later.
- `delete_inbox(inbox_id)` destroys the inbox and every message in it, permanently. There is no undo and no export step.
- `get_usage()` reports plan, inbox count, email volume, and limits.

## Deletion

Confirm the exact address with the user before deleting, and say what goes with it. Deleting an inbox is not a cleanup detail:

- Every message in it is gone, including receipts and anything the user has not read.
- Any account registered to that address loses its password-reset path.
- Most services will not let the address be re-added after it stops receiving.

Delete without asking only when the user named that specific inbox for deletion, or when the inbox is one this agent created minutes earlier for a one-shot flow that has finished.

## Patterns

- **One inbox per job.** A support queue, a signup bot, and a notification sender should be separate inboxes, so they can be reasoned about, rate-limited, and torn down independently.
- **Throwaway inboxes** for one-shot verification: create, extract the code with the `verification-codes` skill, delete. Keep it instead if the account will ever need a password reset.
- **Per-customer inboxes** for multi-tenant products, tagged with the customer identifier so `list_inboxes` stays navigable at scale.
- **Per-environment inboxes** so staging traffic never lands in the inbox a human is watching.
- Name and tag at creation time. Renaming later is a dashboard or REST operation, not an MCP tool.

## Plan awareness

Call `get_usage` before bulk work rather than discovering a limit mid-run. Limits are enforced at the call, so a batch that exceeds them fails partway through instead of queueing.

| Plan | Price | Inboxes | Email / month |
|---|---|---|---|
| Free | $0 | 5 | 5,000 |
| Hobby | $9 | 15 | 15,000 |
| Pro | $29 | 100 | 100,000 |
| Scale | $99 | 500 | 500,000 |

Overages bill per extra inbox and per 1,000 extra emails. Custom domains are added and verified in the dashboard at app.deadsimple.email; once verified, new inboxes can use them.

## Boundaries

MCP tools cover inbox create, list, and delete. Bulk creation, bulk deletion, inbox updates, custom domains, API keys, and workspaces are REST and SDK operations. See the `deadsimple-sdk` skill. Billing and plan changes are dashboard-only and are not reachable from any agent tool, including OAuth-connected clients.
