import pytest

from torion.adapters.auth.oidc import OidcConfig, OidcAuthenticator
from torion.adapters.auth.device_flow import DeviceAuthorizationClient
from torion.adapters.http_api import _extract_bearer_token
from torion.adapters.auth.pkce import PkceClient
from torion.adapters.auth.token_exchange import TokenSet, exchange_code


def test_oidc_config_rejects_non_https_jwks() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        OidcConfig("https://issuer.example", "torion-api", "http://issuer/jwks")


def test_oidc_config_requires_identity_parameters() -> None:
    with pytest.raises(ValueError, match="issuer and audience"):
        OidcConfig("", "", "https://issuer.example/jwks")


def test_oidc_config_from_environment_requires_all_values(monkeypatch) -> None:
    monkeypatch.delenv("TORION_OIDC_ISSUER", raising=False)
    monkeypatch.delenv("TORION_OIDC_AUDIENCE", raising=False)
    monkeypatch.delenv("TORION_OIDC_JWKS_URL", raising=False)
    with pytest.raises(ValueError, match="issuer and audience"):
        OidcConfig.from_environment()


def test_oidc_config_from_environment_reads_tenant_claim(monkeypatch) -> None:
    monkeypatch.setenv("TORION_OIDC_ISSUER", "https://issuer.example")
    monkeypatch.setenv("TORION_OIDC_AUDIENCE", "torion-api")
    monkeypatch.setenv("TORION_OIDC_JWKS_URL", "https://issuer.example/jwks")
    monkeypatch.setenv("TORION_OIDC_TENANT_CLAIM", "https://torion.example/tenant")
    config = OidcConfig.from_environment()
    assert config.tenant_claim == "https://torion.example/tenant"


def test_authenticator_rejects_empty_token_without_network() -> None:
    authenticator = OidcAuthenticator(
        OidcConfig(
            "https://issuer.example",
            "torion-api",
            "https://issuer.example/jwks",
        )
    )
    with pytest.raises(ValueError, match="bearer token"):
        authenticator.authenticate(" ")


def test_device_flow_rejects_non_https_issuer() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        DeviceAuthorizationClient("http://issuer.example", "client-id", "torion-api")


def test_device_flow_parses_device_code_without_exposing_secret() -> None:
    client = DeviceAuthorizationClient(
        "https://issuer.example", "client-id", "torion-api"
    )
    payload = {
        "device_code": "device-secret",
        "user_code": "ABCD-EFGH",
        "verification_uri": "https://issuer.example/activate",
        "expires_in": 600,
        "interval": 5,
    }
    challenge = client.parse_challenge(payload)
    assert challenge.user_code == "ABCD-EFGH"
    assert challenge.verification_uri == "https://issuer.example/activate"
    assert "device-secret" not in repr(challenge)


def test_pkce_request_uses_s256_and_never_a_client_secret() -> None:
    request = PkceClient(
        "https://issuer.example", "public-client", "https://api.torion.matrix"
    ).create_authorization_request("http://127.0.0.1:8765/callback")
    assert "response_type=code" in request.authorization_url
    assert "code_challenge_method=S256" in request.authorization_url
    assert "client_secret" not in request.authorization_url
    assert len(request.state) >= 43
    assert len(request.code_verifier) >= 43


def test_pkce_rejects_non_loopback_http_redirect() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        PkceClient(
            "https://issuer.example", "public-client", "https://api.torion.matrix"
        ).create_authorization_request("http://example.test/callback")


def test_pkce_requires_openid_scope() -> None:
    with pytest.raises(ValueError, match="openid"):
        PkceClient(
            "https://issuer.example", "public-client", "https://api.torion.matrix"
        ).create_authorization_request(
            "https://client.example/callback", scope="profile"
        )


def test_pkce_callback_requires_matching_state() -> None:
    with pytest.raises(ValueError, match="state mismatch"):
        PkceClient.parse_callback(
            "https://client.example/callback?code=one&state=wrong", "expected"
        )


def test_pkce_callback_rejects_errors_and_fragments() -> None:
    with pytest.raises(ValueError, match="authorization was rejected"):
        PkceClient.parse_callback(
            "https://client.example/callback?error=access_denied&state=s", "s"
        )
    with pytest.raises(ValueError, match="fragment"):
        PkceClient.parse_callback(
            "https://client.example/callback?code=one&state=s#token", "s"
        )


def test_token_set_repr_redacts_tokens() -> None:
    assert "secret" not in repr(TokenSet("secret", "Bearer", 60))


def test_token_exchange_rejects_non_https_endpoint() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        exchange_code(
            "http://issuer.example/token",
            "client",
            "code",
            "verifier",
            "https://client/cb",
        )


def test_http_api_rejects_missing_bearer_token() -> None:
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as error:
        _extract_bearer_token(None)
    assert error.value.status_code == 401


def test_http_api_accepts_only_bearer_scheme() -> None:
    from fastapi import HTTPException

    with pytest.raises(HTTPException, match="invalid bearer"):
        _extract_bearer_token("Basic abc")
    assert _extract_bearer_token("Bearer token-value") == "token-value"
