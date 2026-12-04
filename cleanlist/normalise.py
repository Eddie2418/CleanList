"""Clean contact fields so that the same person looks the same in every source."""

from __future__ import annotations

import re

COMPANY_SUFFIXES = re.compile(r"\b(ltd|limited|llp|plc|inc|co|company|group)\b\.?", re.I)


def normalise_email(value: str | None) -> str:
    """Lower case, trim, and drop a +tag so anna+news@x.com equals anna@x.com."""
    email = (value or "").strip().lower()
    if "@" not in email:
        return ""
    local, _, domain = email.partition("@")
    return f"{local.split('+', 1)[0]}@{domain}"


def normalise_phone(value: str | None, default_country: str = "44") -> str:
    """Return digits only with a country code, so 07700 900123 equals +44 7700 900123."""
    raw = (value or "").strip()
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return ""
    if raw.startswith("+"):
        return digits
    if digits.startswith("00"):
        return digits[2:]
    if digits.startswith("0"):
        return default_country + digits[1:]
    return digits


def normalise_name(value: str | None) -> str:
    """Lower case and collapse spaces and punctuation: ' Anna  O'Brien ' -> 'anna obrien'."""
    name = re.sub(r"[^\w\s-]", "", (value or "").lower())
    return re.sub(r"\s+", " ", name).strip()


def normalise_company(value: str | None) -> str:
    """Like a name, with legal suffixes removed: 'Acme Ltd.' -> 'acme'."""
    company = COMPANY_SUFFIXES.sub("", (value or "").lower())
    return normalise_name(company)
