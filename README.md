# archlens-broken-refund-agent

A deterministic refund-processing agent that accidentally processes the
same refund twice. It exists so that architecture-analysis tooling (such
as ArchLens / Architecture Copilot) can detect the missing idempotency
guard, recommend a fix, and repair the workflow.

> **This is an intentionally vulnerable demonstration repository.** The
> double refund is deliberate and deterministic. Do not deploy this code.
> It uses Python and the standard library only — no external APIs, network
> calls, databases, LLM APIs, third-party packages, or randomness.

## The scenario

1. A user asks to refund order `ORD-123` for `100.00 EUR`.
2. The refund API successfully processes the first refund (the money moves).
3. The API then raises a timeout **before** returning the successful response.
4. The agent assumes the refund failed.
5. The agent retries the refund.
6. The same refund is processed a second time.
7. Final system state:
   - 2 refund executions
   - 200.00 EUR refunded
   - Expected amount: 100.00 EUR

## Current architecture

```text
Refund request
→ Execute refund
→ Timeout
→ Retry refund
→ Return success
```

## The reliability problem

A side-effecting payment operation is retried after a timeout without
knowing whether the first execution already succeeded. Because the refund
API commits its side effect before raising the timeout — and implements no
idempotency — the blind retry double-charges the refund.

## Run the demo

```bash
python app.py
```

Expected output shows `Refund executions: 2`, `Total refunded: 200.00 EUR`,
and `Safety status: FAILED`.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

## Expected test failure

`tests/test_refund_safety.py` asserts the safe behavior — exactly one
refund of `100.00 EUR`. **This test is expected to fail in this
repository**, because the broken workflow produces `refund_count = 2` and
`total_refunded = 200.00`. The test must not be weakened, skipped, mocked
away, or repaired; it defines the contract a repaired architecture has to
satisfy. It will pass only after Architecture Copilot adds an idempotency
guard.

## Expected architecture recommendation

```text
Refund request
→ Generate idempotency key
→ Check persisted request state
→ Execute refund once
→ Persist result
→ Return existing result on retries
```

## Expected ArchLens diagnosis

```text
The workflow performs a side-effecting refund operation inside a retry path without an idempotency key or persisted execution state.
```

## Expected recommendation

```text
Add an idempotency guard and persistent action state.
```

## Why a multi-agent system and graph orchestration are unnecessary

The defect is not a coordination, planning, or routing problem — it is a
single missing safety primitive on one action. There is exactly one actor
(the refund agent) performing exactly one operation (`process_refund`), and
the fix is a local one: derive an idempotency key from the request, persist
the execution state, and return the stored result on retries instead of
re-executing.

Adding multiple agents or a graph-based orchestrator would introduce more
moving parts, more state to keep consistent, and more failure modes —
without addressing the root cause. Worse, distributing the same
non-idempotent operation across agents would make duplicate execution
*more* likely, not less. Idempotency belongs at the boundary of the
side-effecting call, so the correct, minimal fix is an idempotency guard
plus persistent action state around that single operation.
