"""Refund agent.

The agent is a thin wrapper over the payment provider's refund API. It has
deliberately no safety logic: no idempotency key, no persisted request
state, and no way to detect whether a previous attempt already succeeded.
"""

from src.refund_api import process_refund


def execute_refund(order_id: str, amount: float) -> dict[str, object]:
    """Execute a single refund by calling the payment API.

    There is intentionally no idempotency handling here. Each invocation is
    a fresh, unguarded call to ``process_refund``, so if this is called
    twice for the same order the refund happens twice.
    """
    return process_refund(order_id, amount)
