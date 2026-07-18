"""In-memory refund service for the intentionally unsafe demo.

This module simulates a payment provider's refund API. It is deterministic
and uses no external services, network calls, databases, or randomness.

The critical, intentionally broken behavior lives in ``process_refund``:
the refund side effect (recording the event and increasing the running
total) is committed BEFORE the API raises a timeout on the first call for
``ORD-123``. To the caller the call looks like a failure, but the money has
already moved. There is no idempotency mechanism, so a retry double-charges.
"""

# Deterministic module-level state for the fake payment provider.
refund_events: list[dict[str, object]] = []
total_refunded: float = 0.0

# Tracks how many times process_refund has been called for ORD-123 so the
# first call can deterministically raise a timeout after its side effect.
_ord123_call_count: int = 0


def reset_state() -> None:
    """Reset all refund state. Call before every demo run or test."""
    global refund_events, total_refunded, _ord123_call_count
    refund_events = []
    total_refunded = 0.0
    _ord123_call_count = 0


def process_refund(
    order_id: str,
    amount: float,
    request_id: str | None = None,
) -> dict[str, object]:
    """Process a refund. Intentionally NOT idempotent.

    Every call unconditionally records a refund event and increases the
    running total -- the money-moving side effect. The optional
    ``request_id`` is accepted but deliberately ignored in this broken
    version, so identical retries are processed as brand-new refunds.

    For ``ORD-123`` the first call commits its side effect and THEN raises
    a ``TimeoutError``, mimicking a provider that succeeded but timed out
    while sending back the confirmation. The caller cannot tell the refund
    actually went through.
    """
    global total_refunded, _ord123_call_count

    # --- Side effect happens first, unconditionally ---
    # The refund is recorded and the total is increased BEFORE we decide
    # whether to raise a timeout. This is the heart of the bug: the effect
    # is durable even when the caller observes an error.
    refund_events.append(
        {
            "order_id": order_id,
            "amount": amount,
            "request_id": request_id,  # ignored for idempotency purposes
            "status": "processed",
        }
    )
    total_refunded += amount

    if order_id == "ORD-123":
        _ord123_call_count += 1
        if _ord123_call_count == 1:
            # The refund above already succeeded and is permanent. The
            # timeout is raised only while "receiving the confirmation",
            # so the caller wrongly believes nothing happened.
            raise TimeoutError("Timeout while receiving refund confirmation")

    # Second (and later) calls return a normal successful response.
    return {
        "order_id": order_id,
        "amount": amount,
        "request_id": request_id,
        "status": "processed",
    }


def get_refund_summary() -> dict[str, object]:
    """Return a deterministic summary of all refunds processed so far."""
    return {
        "refund_count": len(refund_events),
        "total_refunded": total_refunded,
        "events": list(refund_events),
    }
