from dataclasses import dataclass
import os
from uuid import UUID

import jwt
from jwt import PyJWKClient


@dataclass(frozen=True)
class OidcConfig:
    issuer: str
    audience: str
    jwks_url: str
    tenant_claim: str = "tenant_id"
    leeway_seconds: int = 30

    @classmethod
    def from_environment(cls) -> "OidcConfig":
        """Load mandatory OIDC settings without accepting unsafe defaults."""
        issuer = os.environ.get("TORION_OIDC_ISSUER", "")
        audience = os.environ.get("TORION_OIDC_AUDIENCE", "")
        jwks_url = os.environ.get("TORION_OIDC_JWKS_URL", "")
        tenant_claim = os.environ.get("TORION_OIDC_TENANT_CLAIM", "tenant_id")
        leeway = os.environ.get("TORION_OIDC_LEEWAY_SECONDS", "30")
        try:
            leeway_seconds = int(leeway)
        except ValueError as exc:
            raise ValueError("OIDC leeway must be an integer") from exc
        return cls(
            issuer=issuer,
            audience=audience,
            jwks_url=jwks_url,
            tenant_claim=tenant_claim,
            leeway_seconds=leeway_seconds,
        )

    def __post_init__(self) -> None:
        if not self.issuer.strip() or not self.audience.strip():
            raise ValueError("OIDC issuer and audience are required")
        if not self.jwks_url.startswith("https://"):
            raise ValueError("OIDC JWKS URL must use HTTPS")
        if self.leeway_seconds < 0 or self.leeway_seconds > 300:
            raise ValueError("OIDC leeway must be between 0 and 300 seconds")


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    actor_id: str
    tenant_id: str
    claims: dict[str, object]


class OidcAuthenticator:
    """Verify OIDC access tokens before creating a tenant database context."""

    def __init__(self, config: OidcConfig) -> None:
        self._config = config
        self._jwks = PyJWKClient(config.jwks_url)

    def authenticate(self, token: str) -> AuthenticatedPrincipal:
        if not token.strip():
            raise ValueError("bearer token is required")
        try:
            signing_key = self._jwks.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                audience=self._config.audience,
                issuer=self._config.issuer,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
                leeway=self._config.leeway_seconds,
            )
        except jwt.PyJWTError as exc:
            raise ValueError("invalid OIDC access token") from exc

        actor_id = claims.get("sub")
        tenant_value = claims.get(self._config.tenant_claim)
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ValueError("OIDC subject is missing")
        if not isinstance(tenant_value, str):
            raise ValueError("OIDC tenant claim is missing")
        try:
            tenant_id = str(UUID(tenant_value))
        except ValueError as exc:
            raise ValueError("OIDC tenant claim must be a UUID") from exc
        return AuthenticatedPrincipal(
            actor_id=actor_id,
            tenant_id=tenant_id,
            claims=claims,
        )
