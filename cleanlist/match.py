"""Group contacts that are the same person and merge each group into one record."""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher

from .normalise import normalise_company, normalise_email, normalise_name, normalise_phone

NAME_THRESHOLD = 0.88


@dataclass
class Contact:
    contact_id: str
    name: str = ""
    email: str = ""
    phone: str = ""
    company: str = ""
    source: str = ""
    created: str = ""  # ISO date
    consent: str = ""  # "yes", "no" or "" when unknown


@dataclass
class Merged:
    """One real person, built from one or more source records."""

    name: str
    email: str
    phone: str
    company: str
    consent: str
    first_seen: str
    source_ids: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    matched_on: list[str] = field(default_factory=list)


def name_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalise_name(a), normalise_name(b)).ratio()


def match_reason(a: Contact, b: Contact) -> str | None:
    """Why two contacts are the same person, or None if they are not.

    Email and phone are strong identifiers. A name alone is not, so a name match
    also needs the same company.
    """
    email_a, email_b = normalise_email(a.email), normalise_email(b.email)
    if email_a and email_a == email_b:
        return "email"
    phone_a, phone_b = normalise_phone(a.phone), normalise_phone(b.phone)
    if phone_a and phone_a == phone_b:
        return "phone"
    company_a, company_b = normalise_company(a.company), normalise_company(b.company)
    if company_a and company_a == company_b and name_similarity(a.name, b.name) >= NAME_THRESHOLD:
        return "name+company"
    return None


def group_duplicates(contacts: list[Contact]) -> list[tuple[list[Contact], list[str]]]:
    """Return groups of matching contacts with the reasons they matched.

    Uses union-find so that if A matches B and B matches C, all three end up in
    one group even when A and C share nothing directly.
    """
    parent = list(range(len(contacts)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    reasons: dict[int, set[str]] = {}
    for i in range(len(contacts)):
        for j in range(i + 1, len(contacts)):
            reason = match_reason(contacts[i], contacts[j])
            if reason:
                root_i, root_j = find(i), find(j)
                merged_reasons = reasons.pop(root_i, set()) | reasons.pop(root_j, set()) | {reason}
                parent[root_j] = root_i
                reasons[root_i] = merged_reasons

    groups: dict[int, list[Contact]] = {}
    for index, contact in enumerate(contacts):
        groups.setdefault(find(index), []).append(contact)
    return [(members, sorted(reasons.get(root, set()))) for root, members in groups.items()]


def merge_consent(values: list[str]) -> str:
    """The most cautious answer wins: any 'no' means no, and unknown stays unknown."""
    cleaned = [v.strip().lower() for v in values if v and v.strip()]
    if "no" in cleaned:
        return "no"
    return "yes" if "yes" in cleaned else ""


def merge_group(members: list[Contact], matched_on: list[str]) -> Merged:
    """Build one record from a group, keeping the history of where it came from."""
    ordered = sorted(members, key=lambda c: (c.created or "9999", c.contact_id))

    def first(attribute: str) -> str:
        return next((getattr(c, attribute) for c in ordered if getattr(c, attribute)), "")

    return Merged(
        name=max((c.name for c in ordered), key=len, default=""),
        email=normalise_email(first("email")),
        phone=normalise_phone(first("phone")),
        company=first("company"),
        consent=merge_consent([c.consent for c in ordered]),
        first_seen=ordered[0].created,
        source_ids=[c.contact_id for c in ordered],
        sources=sorted({c.source for c in ordered if c.source}),
        matched_on=matched_on,
    )


def dedupe(contacts: list[Contact]) -> list[Merged]:
    merged = [merge_group(members, reasons) for members, reasons in group_duplicates(contacts)]
    return sorted(merged, key=lambda m: (m.first_seen, m.source_ids[0]))
