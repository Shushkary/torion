"""Pure Authorization Code + PKCE request construction.

This module deliberately does not perform browser automation or token exchange.
It keeps the verifier and state in the caller's short-lived session only.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urlparse


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


@dataclass(frozen=True)
class PkceAuthorizationRequest:
    authorization_url: str
    state: str
    code_verifier: str


class PkceClient:
    """Build a public-client authorization request without a client secret."""

    def __init__(self, issuer: str, client_id: str, audience: str) -> None:
        parsed = urlparse(issuer)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("OIDC issuer must use HTTPS")
        if not client_id.strip() or not audience.strip():
            raise ValueError("OIDC client_id and audience are required")
        self.issuer = issuer.rstrip("/")
        self.client_id = client_id
        self.audience = audience

    def create_authorization_request(
        self, redirect_uri: str, scope: str = "openid profile email"
    ) -> PkceAuthorizationRequest:
        redirect = urlparse(redirect_uri)
        if redirect.scheme not in {"http", "https"} or not redirect.netloc:
            raise ValueError("OIDC redirect URI must be absolute")
        if redirect.scheme == "http" and redirect.hostname not in {
            "127.0.0.1",
            "localhost",
            "[::1]",
        }:
            raise ValueError("non-loopback redirect URI must use HTTPS")
        if not scope.strip() or "openid" not in scope.split():
            raise ValueError("OIDC scope must include openid")

        state = _base64url(secrets.token_bytes(32))
        verifier = _base64url(secrets.token_bytes(32))
        challenge = _base64url(hashlib.sha256(verifier.encode("ascii")).digest())
        query = urlencode(
            {
                "response_type": "code",
                "client_id": self.client_id,
                "redirect_uri": redirect_uri,
                "scope": scope,
                "audience": self.audience,
                "state": state,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            }
        )
        return PkceAuthorizationRequest(
            f"{self.issuer}/authorize?{query}", state, verifier
        )

    @staticmethod
    def parse_callback(callback_uri: str, expected_state: str) -> str:
        """Return a one-time authorization code after validating the callback."""

        parsed = urlparse(callback_uri)
        query = parse_qs(parsed.query, keep_blank_values=True)
        if parsed.fragment:
            raise ValueError("OIDC callback must not contain a fragment")
        if query.get("error"):
            raise ValueError("OIDC authorization was rejected")
        states = query.get("state", [])
        codes = query.get("code", [])
        if len(states) != 1 or states[0] != expected_state:
            raise ValueError("OIDC callback state mismatch")
        if len(codes) != 1 or not codes[0].strip():
            raise ValueError("OIDC callback lacks authorization code")
        return codes[0]
