"""Simulated payment gateway (pure; brief: payments are simulated, MAIN_PLAN 9.2 rules)."""

from dataclasses import dataclass

UPI_OK_SUFFIX = "@okbank"
UPI_DECLINED = "declined@okbank"
CARD_OK = "4111111111111111"
CARD_DECLINED = "4000000000000002"
BANK_OK = "SANDBOX"
BANK_DECLINED = "SANDBOX_FAIL"
DECLINED_MESSAGE = "Declined by the sandbox bank. No money moved. Please try again."
UNKNOWN_MESSAGE = "This test payment detail is not recognised by the sandbox. No money moved."


@dataclass
class SandboxResult:
    """What the sandbox bank answered."""

    succeeded: bool
    gateway_ref: str | None
    failure_reason: str | None


# Decide success from the test details; gateway_ref = SBX-<METHOD>-<6 digits>.
def charge(method: str, detail: str, amount: int, sequence: int) -> SandboxResult:
    """Return the sandbox result for a payment of amount rupees."""
    approved = {
        "UPI": detail.endswith(UPI_OK_SUFFIX) and detail != UPI_DECLINED,
        "CARD": detail == CARD_OK,
        "NETBANKING": detail == BANK_OK,
    }[method]
    declined = detail in {UPI_DECLINED, CARD_DECLINED, BANK_DECLINED}
    if approved and amount > 0:
        return SandboxResult(True, f"SBX-{method}-{sequence:06d}", None)
    return SandboxResult(False, None, DECLINED_MESSAGE if declined else UNKNOWN_MESSAGE)
