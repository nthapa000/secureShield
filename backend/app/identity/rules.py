"""Pure identity rules: field validation, age and city lookup. No database, no network."""

import re
from dataclasses import dataclass
from datetime import date

PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
PIN_RE = re.compile(r"^[1-9][0-9]{5}$")
MOBILE_RE = re.compile(r"^[6-9][0-9]{9}$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,59}$")
MIN_PASSWORD_LENGTH = 8
MIN_CUSTOMER_AGE = 18  # brief: customers must be adults
MAX_PLAUSIBLE_AGE = 109  # age 110 or more is treated as a typing mistake (dataset rule)
DEFAULT_CITY = "Other"


@dataclass
class FieldError:
    """One invalid field: camelCase name, machine code and plain message."""

    field: str
    code: str
    message: str


# Completed years on a date (leap-day birthdays count from 1 March in non-leap years).
def age_on(dob: date, on: date) -> int:
    """Return the age in completed years."""
    return on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))


# At least 8 characters with upper, lower, digit and a special character.
def password_is_strong(password: str) -> bool:
    """Return True when the password meets the policy."""
    return (
        len(password) >= MIN_PASSWORD_LENGTH
        and re.search(r"[A-Z]", password) is not None
        and re.search(r"[a-z]", password) is not None
        and re.search(r"[0-9]", password) is not None
        and re.search(r"[^A-Za-z0-9]", password) is not None
    )


# City for a PIN code from the (city, from, to) ranges; "Other" when none matches.
def city_for_pin(pin: str, ranges: list[tuple[str, int, int]]) -> str:
    """Return the city name for the PIN."""
    for city, pin_from, pin_to in ranges:
        if pin_from <= int(pin) <= pin_to:
            return city
    return DEFAULT_CITY


# Check the date of birth: a real date, not in the future, plausible, at least 18.
def dob_error(dob_text: str, today: date) -> FieldError | None:
    """Return the first problem with the date of birth, or None."""
    try:
        dob = date.fromisoformat(dob_text)
    except ValueError:
        return FieldError("dob", "INVALID_DATE", "Enter a valid date of birth (YYYY-MM-DD).")
    if dob > today:
        return FieldError("dob", "IN_FUTURE", "Date of birth cannot be in the future.")
    if age_on(dob, today) > MAX_PLAUSIBLE_AGE:
        return FieldError("dob", "IMPLAUSIBLE", "Please check the date of birth.")
    if age_on(dob, today) < MIN_CUSTOMER_AGE:
        return FieldError("dob", "UNDER_18", "You must be at least 18 years old to register.")
    return None


# Validate every registration field and return all errors at once.
def validate_registration(data: dict, today: date) -> list[FieldError]:
    """Return one FieldError per invalid field (empty list means valid)."""
    errors: list[FieldError] = []
    name = (data.get("fullName") or "").strip()
    if not name:
        errors.append(FieldError("fullName", "REQUIRED", "Full name is required."))
    elif not NAME_RE.match(name):
        errors.append(FieldError("fullName", "INVALID_CHARACTERS_OR_LENGTH", "Use letters only."))
    if problem := dob_error(str(data.get("dob") or ""), today):
        errors.append(problem)
    if not MOBILE_RE.match(str(data.get("mobile") or "")):
        errors.append(
            FieldError(
                "mobile",
                "FORMAT_10_DIGITS_STARTING_6_TO_9",
                "Mobile must be 10 digits starting with 6, 7, 8 or 9.",
            )
        )
    if not EMAIL_RE.match(str(data.get("email") or "")):
        errors.append(FieldError("email", "INVALID_FORMAT", "Enter a valid email address."))
    if not PAN_RE.match(str(data.get("pan") or "").strip().upper()):
        errors.append(
            FieldError(
                "pan",
                "FORMAT_5_LETTERS_4_DIGITS_1_LETTER",
                "PAN must be 5 letters, 4 digits and 1 letter, for example ABCDE1234F.",
            )
        )
    if not PIN_RE.match(str(data.get("pinCode") or "")):
        errors.append(FieldError("pinCode", "FORMAT_6_DIGITS", "PIN code must be 6 digits."))
    password = str(data.get("password") or "")
    if not password_is_strong(password):
        errors.append(
            FieldError("password", "WEAK", "Use 8+ characters with upper, lower, digit and symbol.")
        )
    confirm = data.get("confirmPassword")
    if confirm is not None and confirm != password:
        errors.append(FieldError("confirmPassword", "MISMATCH", "Passwords do not match."))
    if data.get("consentTerms") is not True:
        errors.append(FieldError("consentTerms", "REQUIRED", "Please accept the terms."))
    if data.get("consentKyc") is not True:
        errors.append(FieldError("consentKyc", "REQUIRED", "Please consent to the KYC check."))
    return errors
