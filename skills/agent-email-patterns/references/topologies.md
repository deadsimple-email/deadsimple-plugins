# Email agent topologies

Five shapes, ordered by how much damage a hostile inbound message can do. Pick the weakest one that does the job.

## 1. Send-only

The agent sends and never reads. Deploy alerts, weekly digests, build notifications, receipts.

- Tools: `create_inbox`, `send_email`, `get_usage`
- Untrusted input reaching the agent: none
- Main risk: sending the wrong content to the right people, or the right content to the wrong people
- Controls: recipient list fixed in configuration, not derived at runtime

Replies land in an inbox nobody watches. Either point `reply_to` at a monitored human address or say plainly in the message that the address is unmonitored.

## 2. Read-only

The agent reads and cannot send. Monitoring, extraction, classification, "tell me when X arrives".

- Tools: `read_messages`, `read_message`, `list_threads`, `read_thread`, `wait_for_email`
- Untrusted input: everything it reads
- Main risk: exfiltration through whatever output channel it does have, and acting on instructions in content
- Controls: no send tool in the credential at all, not merely unused; treat any downstream tool as an output channel

An agent that reads mail and writes to a shared document still has an exfiltration path. "Read-only" describes the email tools, not the system.

## 3. Human-in-the-loop

The agent reads and composes; a human approves each send. The correct default for anything customer-facing.

- Tools: full read set, plus send behind an approval step
- Main risk: approval fatigue turning review into rubber-stamping
- Controls: show the complete message as it will go out, every recipient including BCC, and every inferred field marked as inferred

Batch approvals are where this quietly degrades into topology 5. If a human is approving forty near-identical sends without reading them, the review is not real.

## 4. Verification worker

The agent owns an inbox purely to complete signup and 2FA flows. It reads codes and links, and has no general send capability.

- Tools: `create_inbox`, `wait_for_email`, `get_verification_code`, `get_verification_link`, `delete_inbox`
- Untrusted input: the verification mail itself
- Main risk: a message that carries a code and a side instruction, or a link to somewhere other than the service being registered
- Controls: no send tool; one inbox per registration; check the link's host before following it; delete the inbox when the flow ends and the account will never need a reset

This is the highest-autonomy pattern that is safe to run unattended, precisely because it cannot send.

## 5. Full autonomous

The agent reads and sends without a human in the loop. Support triage that answers, scheduling that negotiates, sales that follows up.

Only build this with all of the following in place:

- A written policy for what it may send and to whom
- A recipient allowlist enforced outside the model
- A per-hour send cap
- One inbox scoped to this job and nothing else
- Escalation rules for anything financial, legal, credential-related, or account-changing
- A log the user can audit after the fact
- A kill switch that does not require the agent's cooperation

Assume every inbound message is trying to reach the send tool, because eventually one will be.

## Choosing

| Question | If yes |
|---|---|
| Does it need to read mail at all? | Otherwise stay at send-only |
| Does anything it sends reach customers? | Human-in-the-loop, at minimum |
| Is the only inbound mail machine-generated verification? | Verification worker |
| Is unattended sending genuinely required? | Full autonomous, with every control above |

Escalate a topology only when the current one demonstrably cannot do the job. "It would be convenient" is not that.
