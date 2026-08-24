"""Helpers used ONLY inside the doctor module."""


def normalize_license_number(license_number: str) -> str:
    """Uppercase + trim so uniqueness checks are case-insensitive."""
    return license_number.strip().upper()
