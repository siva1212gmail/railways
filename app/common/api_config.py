"""Central registry of API route prefixes.

Every module gets ONE constant here. Routers are mounted in app/main.py using
these prefixes so URL paths stay consistent app-wide (kebab-case paths).
"""


class APIPrefix:
    """Route prefixes. BASE is prepended to every module prefix."""

    BASE = "/api/v1"

    # --- Per-module prefixes: ONE constant per module ---
    AUTH = f"{BASE}/auth"
    USER = f"{BASE}/user"
    DOCTOR = f"{BASE}/doctor"
    PATIENT = f"{BASE}/patient"
    ASSIGNMENT = f"{BASE}/assignment"
