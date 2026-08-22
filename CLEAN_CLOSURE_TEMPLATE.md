# Clean Closure / Handoff Note

Use this note whenever another person or role must continue work on an incident. Do not mark a handoff complete until the recipient and due time are named for every unresolved action.

```text
CLEAN CLOSURE / HANDOFF NOTE
Incident: [ID] | [type]
Status: [READY FOR HANDOFF / BLOCKED - ACTION REQUIRED]
Prepared by: [name] at [date and time]

CURRENT STATE
- Location: [location]
- Incident status: [status]
- Assigned units: [units]

UNRESOLVED FOLLOW-UP
- Action: [specific next action]
- Owner: [named role or person]
- Due by: [date and time]

EXCEPTIONS / ESCALATION
- [risk, missing information, or "None"]

HANDOFF ACCEPTANCE
Recipient: [named role or person]
Acceptance: [accepted / pending acknowledgement]
```

Normal case: the recipient and due time are present, so the note is `READY FOR HANDOFF`.

Exception case: an unresolved action has no recipient or no due time. The note is `BLOCKED - ACTION REQUIRED` and must stay visible until ownership and timing are assigned.
