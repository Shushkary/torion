"""Minimal HTTPS Authorization Code token exchange for a public PKCE client."""

from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class TokenSet:
    access_token: str
    token_type: str
    expires_in: int | None
    refresh_token: str | None = None

    def __repr__(self) -> str:
        return "TokenSet(access_token='<redacted>', token_type=%r, expires_in=%r)" % (
            self.token_type,
            self.expires_in,
        )


def exchange_code(
    token_url: str,
    client_id: str,
    code: str,
    code_verifier: str,
    redirect_uri: str,
    *,
    timeout_seconds: float = 10.0,
) -> TokenSet:
    parsed = urlparse(token_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("OIDC token endpoint must use HTTPS")
    if not all(
        value.strip() for value in (client_id, code, code_verifier, redirect_uri)
    ):
        raise ValueError("OIDC token exchange parameters are required")
    body = urlencode(
        {
            "grant_type": "authorization_code",
            "client_id": client_id,
            "code": code,
            "code_verifier": code_verifier,
            "redirect_uri": redirect_uri,
        }
    ).encode("ascii")
    request = Request(
        token_url,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urlopen(request, timeout=timeout_seconds) as response:
        payload = json.loads(response.read().decode("utf-8"))
    access_token = payload.get("access_token")
    token_type = payload.get("token_type", "Bearer")
    expires_in = payload.get("expires_in")
    if not isinstance(access_token, str) or not access_token:
        raise ValueError("OIDC token response lacks access_token")
    if not isinstance(token_type, str) or not token_type:
        raise ValueError("OIDC token response has invalid token_type")
    if expires_in is not None and (not isinstance(expires_in, int) or expires_in <= 0):
        raise ValueError("OIDC token response has invalid expiry")
    refresh_token = payload.get("refresh_token")
    if refresh_token is not None and not isinstance(refresh_token, str):
        raise ValueError("OIDC token response has invalid refresh_token")
    return TokenSet(access_token, token_type, expires_in, refresh_token)
