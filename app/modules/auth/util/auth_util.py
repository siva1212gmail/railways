"""Helpers used ONLY inside the auth module.

Kept independent from app.modules.user on purpose — modules must not
import each other's internals (RULES.md §2).
"""


def build_token_payload(user) -> dict:
    """JWT claims for a user row: {"sub": user_id, "role": ...} (exp added by security)."""
    return {"sub": str(user.id), "role": user.role}
