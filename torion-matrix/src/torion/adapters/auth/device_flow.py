from dataclasses import dataclass
from typing import Mapping
from urllib.parse import urlparse


@dataclass(frozen=True)
class DeviceChallenge:
    """User-facing device-flow data; the device code is deliberately excluded."""

    user_code: str
    verification_uri: str
    expires_in: int
    interval_seconds: int


class DeviceAuthorizationClient:
    """Configuration boundary for Auth0 Device Authorization Flow.

    Network transport and token polling are intentionally not implemented here.
    The adapter only validates provider configuration and safely represents the
    user-facing challenge. Token verification remains in ``OidcAuthenticator``.
    """

    def __init__(self, issuer: str, client_id: str, audience: str) -> None:
        parsed = urlparse(issuer)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("OIDC device-flow issuer must use HTTPS")
        if not client_id.strip() or not audience.strip():
            raise ValueError("OIDC device-flow client_id and audience are required")
        self.issuer = issuer.rstrip("/")
        self.client_id = client_id
        self.audience = audience

    @property
    def device_authorization_url(self) -> str:
        return f"{self.issuer}/oauth/device/code"

    @property
    def token_url(self) -> str:
        return f"{self.issuer}/oauth/token"

    @staticmethod
    def parse_challenge(payload: Mapping[str, object]) -> DeviceChallenge:
        user_code = payload.get("user_code")
        verification_uri = payload.get("verification_uri_complete") or payload.get(
            "verification_uri"
        )
        expires_in = payload.get("expires_in")
        interval = payload.get("interval", 5)
        if not isinstance(user_code, str) or not user_code.strip():
            raise ValueError("OIDC device response lacks user_code")
        if not isinstance(verification_uri, str) or not verification_uri.startswith(
            "https://"
        ):
            raise ValueError("OIDC device response lacks HTTPS verification URI")
        if not isinstance(expires_in, int) or expires_in <= 0:
            raise ValueError("OIDC device response has invalid expiry")
        if not isinstance(interval, int) or interval < 1 or interval > 60:
            raise ValueError("OIDC device response has invalid polling interval")
        return DeviceChallenge(user_code, verification_uri, expires_in, interval)
