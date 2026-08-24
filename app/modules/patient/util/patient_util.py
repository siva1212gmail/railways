"""Helpers used ONLY inside the patient module."""


def normalize_phone(phone: str) -> str:
    """Trim surrounding whitespace; digit-count rules live in the schema."""
    return phone.strip()
