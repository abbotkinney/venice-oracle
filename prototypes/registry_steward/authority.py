"""Fail-closed evaluation of local, explicit authority grants."""
from datetime import datetime, timezone
from typing import Any

def _parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("authority timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)

def authorize(grant: dict[str, Any] | None, *, principal_id: str, action: str,
              resource_type: str, resource_id: str, now: datetime | None = None) -> tuple[bool, str]:
    """Return (allowed, reason). Missing, malformed, stale, or ambiguous grants deny."""
    if not isinstance(grant, dict):
        return False, "missing_grant"
    try:
        if grant.get("schema_version") != "0.1": return False, "unsupported_grant_schema"
        if grant.get("status") != "active": return False, "grant_not_active"
        if grant["principal"].get("id") != principal_id: return False, "principal_mismatch"
        current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        validity = grant["validity"]
        if current < _parse_time(validity["not_before"]): return False, "grant_not_yet_valid"
        if current >= _parse_time(validity["expires_at"]): return False, "grant_expired"
        if grant.get("revocation_ref"): return False, "grant_revoked"
        if action in grant.get("denied_actions", []): return False, "action_explicitly_denied"
        if action not in grant.get("allowed_actions", []): return False, "action_not_allowed"
        if not any(x.get("resource_type") == resource_type and x.get("resource_id") == resource_id
                   for x in grant["resource_scope"]): return False, "resource_out_of_scope"
        if grant.get("delegation", {}).get("permitted") is not False: return False, "delegation_must_be_disabled"
        if grant.get("delegation", {}).get("max_depth") != 0: return False, "delegation_depth_must_be_zero"
    except (KeyError, TypeError, ValueError, AttributeError):
        return False, "malformed_grant"
    return True, "authorized"
