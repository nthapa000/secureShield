"""Masking of personal data for display, logs and anything sent to a model."""

import re

PAN_RE = re.compile(r"[A-Z]{5}[0-9]{4}[A-Z]")
MOBILE_RE = re.compile(r"(?<![0-9])[6-9][0-9]{9}(?![0-9])")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


# ABCDE1234F -> ABCDE****F
def mask_pan(pan: str) -> str:
    """Show the first five and last characters of a PAN."""
    return f"{pan[:5]}****{pan[-1]}"


# 9876543210 -> 98******10
def mask_mobile(mobile: str) -> str:
    """Show the first two and last two digits of a mobile number."""
    return f"{mobile[:2]}******{mobile[-2:]}"


# neha.kulkarni@example.com -> n***@example.com
def mask_email(email: str) -> str:
    """Keep the first letter and the domain of an email address."""
    name, _, domain = email.partition("@")
    return f"{name[:1]}***@{domain}"


# Replace every PAN, email and mobile pattern found in free text.
def mask_pii(text: str) -> str:
    """Return text with PAN, email and mobile patterns masked."""
    text = EMAIL_RE.sub(lambda m: mask_email(m.group()), text)
    text = PAN_RE.sub(lambda m: mask_pan(m.group()), text)
    return MOBILE_RE.sub(lambda m: mask_mobile(m.group()), text)
