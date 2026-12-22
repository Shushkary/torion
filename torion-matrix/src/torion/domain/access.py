from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Consent:
    consent_id: str
    tenant_id: str
    subject_id: str
    purpose: str
    status: str
    granted_at: datetime
    revoked_at: datetime | None
    revision: int

    def __post_init__(self) -> None:
        if self.purpose not in ("INFORMATIONAL", "RESEARCH"):
            raise ValueError("unsupported consent purpose")
        if self.status not in ("ACTIVE", "REVOKED", "EXPIRED"):
            raise ValueError("unsupported consent status")
        if self.revision < 1:
            raise ValueError("consent revision must be positive")
        if self.status == "REVOKED" and self.revoked_at is None:
            raise ValueError("revoked consent requires revoked_at")


@dataclass(frozen=True)
class AccessGrant:
    actor_id: str
    tenant_id: str
    subject_id: str
    role: str
    consent_id: str

    def __post_init__(self) -> None:
        if self.role not in ("OPERATOR", "VERIFIER", "RESEARCHER", "REVIEWER"):
            raise ValueError("unsupported access role")
        if not self.actor_id.strip() or not self.tenant_id.strip():
            raise ValueError("access identity is required")
