# Agent Input/Output Specification

This document explains how agents hand off work to each other.
See `handoff-format.json` for the machine-readable contract.

---

## Why this matters

Agents in a multi-agent pipeline do not share memory or state directly.
The only way to pass information between agents is through explicit
payloads conforming to this spec. Without a shared contract, agents
produce incompatible outputs and pipelines break silently.

---

## The handoff envelope

Every agent-to-agent handoff must use the shape defined in
`handoff-format.json`. Key fields:

| Field | Type | Required | Description |
|---|---|---|---|
| `protocol_version` | string | Yes | Always `"1.0"` — bump if the shape changes |
| `handoff.task_id` | string | Yes | Unique identifier for this task instance |
| `handoff.from_agent` | string | Yes | Name of the sending agent |
| `handoff.to_agent` | string | Yes | Name of the receiving agent |
| `handoff.status` | enum | Yes | `pending` / `in_progress` / `complete` / `failed` |
| `handoff.payload` | object | Yes | Task-specific data (see below) |
| `handoff.notes` | string | No | Warnings or failure reason |
| `handoff.timestamp` | ISO 8601 | No | Time of handoff |
| `context` | object | No | Snapshot of relevant state from `memory/state.json` |

---

## Payload rules

The `payload` object is task-specific. Its shape must be defined in
a schema under `.claude/schemas/` and referenced in the sending agent's
definition.

**The payload must be self-contained.** A receiving agent must be able
to act on it without reading the previous conversation, previous files,
or any other implicit state.

---

## Three rules every agent must follow

1. **Agents do not read each other's working files.** All information
   passes through the handoff payload. Never rely on a receiving agent
   to read your scratch files.

2. **Failed handoffs must set `status` to `"failed"`** and include a
   reason in `notes`. Downstream agents check this field before acting.

3. **Every agent that produces structured output must reference a schema**
   from `.claude/schemas/`. Never let output shape be implicit.

---

## Memory vs payload

| Use | For |
|---|---|
| Handoff `payload` | Task-specific data the next agent needs immediately |
| `memory/state.json` | Pipeline-wide state that multiple agents read across runs |

Do not duplicate data between the two. Write to `memory/state.json`
only when the information needs to survive beyond the current handoff.
