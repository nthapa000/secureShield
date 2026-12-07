"""Pure policy rules (MAIN_PLAN 12.3, 12.4): dates, status, refund, renewal. No DB, no network."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.shared.money import round_half_up

FREE_LOOK_DAYS = 30  # brief SS-F2: free-look ends 30 days after issue
GRACE_DAYS = 30  # brief SS-F3: grace period after the end date
REMINDER_DAYS_BEFORE = 30  # brief SS-F3: reminder 30 days before the end
RENEW_WINDOW_DAYS = 60  # MAIN_PLAN 12.4: "Renew now" opens 60 days before the end
DAYS_IN_YEAR = 365  # MAIN_PLAN 12.4: risk premium is per day of a 365-day year
POLICY_PREFIX = "POL-HF"
CENTURY = 100


@dataclass
class TermDates:
    """The dates of one policy term."""

    start: date
    end: date
    free_look_end: date


@dataclass
class RenewalInfo:
    """Renewal facts shown on My policies."""

    days_to_renewal: int
    reminder_date: date
    renew_now_available: bool
    grace_end: date


@dataclass
class RefundResult:
    """Free-look refund outcome."""

    days_in_force: int
    risk_premium: int
    refund: int
    reason: str


# Completed years on a date (birthday not reached yet means one less).
def age_on(dob: date, on: date) -> int:
    """Return the age in completed years."""
    return on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))


# Same day next year; 29 Feb becomes 28 Feb.
def add_years(day: date, years: int) -> date:
    """Return the date years later."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, day=28)


# Issue tomorrow, one year of cover, free-look 30 days from issue; a renewal starts after the
# old end (MAIN_PLAN 12.3).
def term_dates(issued_on: date, renewal_of_end: date | None = None) -> TermDates:
    """Return start, end and free-look end."""
    start = issued_on + timedelta(days=1)
    if renewal_of_end is not None:
        start = max(renewal_of_end + timedelta(days=1), start)
    end = add_years(start, 1) - timedelta(days=1)
    return TermDates(start, end, issued_on + timedelta(days=FREE_LOOK_DAYS))


# POL-HF-26-004581 from the issue year and the sequence number.
def policy_number(issued_on: date, sequence: int) -> str:
    """Return the human policy number."""
    return f"{POLICY_PREFIX}-{issued_on.year % CENTURY:02d}-{sequence:06d}"


# Display status from the stored state and the dates.
def policy_status(state: str, start: date, end: date, today: date) -> str:
    """Return CANCELLED, STARTS_ON, ACTIVE, GRACE or EXPIRED."""
    if state == "CANCELLED":
        return "CANCELLED"
    if today < start:
        return "STARTS_ON"
    if today <= end:
        return "ACTIVE"
    if today <= end + timedelta(days=GRACE_DAYS):
        return "GRACE"
    return "EXPIRED"


# "26 Nov 2026"
def show_date(day: date) -> str:
    """Return a short readable date."""
    return f"{day.day} {day.strftime('%b %Y')}"


# The words shown next to the status.
def status_label(status: str, start: date, end: date) -> str:
    """Return the customer-facing status label."""
    if status == "STARTS_ON":
        return f"Starts on {show_date(start)}"
    if status == "GRACE":
        return f"In grace period until {show_date(end + timedelta(days=GRACE_DAYS))}"
    return status.capitalize()


# Days to renewal, reminder date, whether "Renew now" shows, and the grace end.
def renewal_info(end: date, status: str, today: date) -> RenewalInfo:
    """Return the renewal block for a policy."""
    days = (end - today).days
    open_now = (status == "ACTIVE" and days <= RENEW_WINDOW_DAYS) or status == "GRACE"
    return RenewalInfo(
        days_to_renewal=days,
        reminder_date=end - timedelta(days=REMINDER_DAYS_BEFORE),
        renew_now_available=open_now,
        grace_end=end + timedelta(days=GRACE_DAYS),
    )


# Free-look refund: premium minus the days of cover used; nothing back after a claim.
def refund(premium_paid: int, start: date, cancel_date: date, has_claim: bool) -> RefundResult:
    """Return days in force, risk premium and refund (caller checks the free-look end)."""
    days = 0 if cancel_date < start else (cancel_date - start).days + 1
    if has_claim:
        reason = "A claim was made on this policy, so no refund is due on cancellation."
        return RefundResult(days, premium_paid, 0, reason)
    risk = round_half_up(Decimal(premium_paid) * days / DAYS_IN_YEAR)
    if days == 0:
        reason = "Free-look cancellation before cover started: full refund."
    else:
        reason = f"Free-look cancellation, no claim: premium minus {days} days of cover."
    return RefundResult(days, risk, premium_paid - risk, reason)
