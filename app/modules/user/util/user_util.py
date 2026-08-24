"""Helpers used ONLY inside the user module."""


def normalize_email(email: str) -> str:
    """Lowercase + trim so uniqueness checks are case-insensitive."""
    return email.strip().lower()
