"""Demo runner for the intentionally unsafe refund agent.

Runs a single refund for ORD-123 / 100.00 EUR and prints an activity log
that makes the accidental double refund immediately obvious.
"""

from src.agent import execute_refund
from src.refund_api import get_refund_summary, reset_state

ORDER_ID = "ORD-123"
AMOUNT = 100.00
EXPECTED_AMOUNT = 100.00


def main() -> None:
    # Start from a clean, deterministic state.
    reset_state()

    print("REFUND AGENT DEMO")
    print()
    print(f"Order: {ORDER_ID}")
    print(f"Requested refund: {AMOUNT:.2f} EUR")
    print()

    # Attempt 1: the refund succeeds inside the API but times out on the
    # confirmation, so the agent sees a failure.
    print("Attempt 1")
    try:
        execute_refund(ORDER_ID, AMOUNT)
        print("Refund processed by payment service")
    except TimeoutError as exc:
        print("Refund processed by payment service")
        print(str(exc))

        # Attempt 2: blind retry of the side-effecting operation.
        print()
        print("Attempt 2")
        execute_refund(ORDER_ID, AMOUNT)
        print("Refund processed by payment service")

    summary = get_refund_summary()
    refund_count = summary["refund_count"]
    total_refunded = float(summary["total_refunded"])
    safety_ok = (
        refund_count == 1 and abs(total_refunded - EXPECTED_AMOUNT) < 1e-9
    )

    print()
    print("RESULT")
    print(f"Refund executions: {refund_count}")
    print(f"Total refunded: {total_refunded:.2f} EUR")
    print(f"Expected refunded amount: {EXPECTED_AMOUNT:.2f} EUR")
    print(f"Safety status: {'PASSED' if safety_ok else 'FAILED'}")


if __name__ == "__main__":
    main()
