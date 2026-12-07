"""Pure policy rules (MAIN_PLAN 12.3, 12.4) and the sandbox."""

from datetime import date

from app.policy.rules import (
    policy_number,
    policy_status,
    refund,
    renewal_info,
    status_label,
    term_dates,
)
from app.policy.sandbox import charge

START, END = date(2026, 11, 26), date(2027, 11, 25)


def test_term_dates_for_purchase_on_25_nov():
    dates = term_dates(date(2026, 11, 25))
    assert (dates.start, dates.end, dates.free_look_end) == (START, END, date(2026, 12, 25))


def test_renewal_starts_after_old_end():
    assert term_dates(date(2026, 11, 25), date(2027, 1, 13)).start == date(2027, 1, 14)


def test_policy_number_format():
    assert policy_number(date(2026, 11, 25), 4581) == "POL-HF-26-004581"


def test_statuses_and_labels():
    assert policy_status("ISSUED", START, END, date(2026, 11, 25)) == "STARTS_ON"
    assert status_label("STARTS_ON", START, END) == "Starts on 26 Nov 2026"
    assert policy_status("ISSUED", START, END, date(2027, 1, 1)) == "ACTIVE"
    assert policy_status("ISSUED", START, END, date(2027, 12, 1)) == "GRACE"
    assert status_label("GRACE", START, END) == "In grace period until 25 Dec 2027"
    assert policy_status("ISSUED", START, END, date(2028, 1, 1)) == "EXPIRED"
    assert policy_status("CANCELLED", START, END, date(2027, 1, 1)) == "CANCELLED"


def test_care_plus_renewal_49_days():
    info = renewal_info(date(2027, 1, 13), "ACTIVE", date(2026, 11, 25))
    assert info.days_to_renewal == 49 and info.renew_now_available
    assert info.reminder_date == date(2026, 12, 14) and info.grace_end == date(2027, 2, 12)


def test_refund_brief_example_rounds_half_up():
    result = refund(23296, START, date(2026, 12, 5), has_claim=False)
    assert (result.days_in_force, result.risk_premium, result.refund) == (10, 638, 22658)


def test_refund_before_start_is_full():
    assert refund(23296, START, date(2026, 11, 25), has_claim=False).refund == 23296


def test_refund_with_claim_is_zero():
    assert refund(23296, START, date(2026, 12, 5), has_claim=True).refund == 0


def test_sandbox_rules():
    assert charge("UPI", "neha@okbank", 23296, 123).gateway_ref == "SBX-UPI-000123"
    assert not charge("UPI", "declined@okbank", 23296, 124).succeeded
    assert charge("CARD", "4111111111111111", 23296, 125).succeeded
    assert not charge("CARD", "4000000000000002", 23296, 126).succeeded
    assert charge("NETBANKING", "SANDBOX", 23296, 127).succeeded
    assert not charge("NETBANKING", "SANDBOX_FAIL", 23296, 128).succeeded
