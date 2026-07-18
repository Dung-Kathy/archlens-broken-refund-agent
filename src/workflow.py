"""Refund workflow.

Current architecture:

    Refund request -> Execute refund -> Timeout -> Retry refund -> Return success

The workflow retries a side-effecting refund after a timeout without any
idempotency key or persisted execution state, so a first attempt that
already moved money is silently repeated.
"""

from src.agent import execute_refund
from src.refund_api import get_refund_summary


def run_refund_workflow(order_id: str, amount: float) -> dict[str, object]:
    """Attempt a refund and blindly retry once on timeout.

    On the first attempt the API commits the refund and then raises a
    ``TimeoutError``. The workflow interprets the timeout as a failure and
    retries -- causing a second, duplicate refund.
    """
    try:
        result = execute_refund(order_id, amount)
    except TimeoutError:
        # BUG: A side-effecting operation is retried without an idempotency key or persisted execution state.
        result = execute_refund(order_id, amount)

    summary = get_refund_summary()

    return {
        "order_id": order_id,
        "requested_amount": amount,
        "result": result,
        "refund_summary": summary,
    }
