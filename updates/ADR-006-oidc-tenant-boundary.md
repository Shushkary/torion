# ADR-006: OIDC authentication and tenant-bound database context

## Status

Accepted as an integration boundary; activation requires a configured OIDC
issuer, audience and tenant claim mapping.

## Decision

The API must verify an OIDC access token before opening a tenant transaction.
Verification requires HTTPS JWKS, an allowlisted algorithm (`RS256` or `ES256`),
issuer, audience, subject, issued-at and expiry claims. The tenant UUID is taken
only from the verified token claim. The database context is set with
`SET LOCAL`, so it expires at transaction end.

PostgreSQL remains bound to localhost. RLS is defense in depth and is not an
authentication mechanism. The API must never accept `tenant_id` from an
unverified request body, query parameter or client-controlled header.

## Scope and risk

Implemented: pure adapter code, negative configuration/token checks, and the
HTTP authentication boundary. No provider-specific token transport, callback
endpoint, or public health-data endpoint is implemented. No real health data
is permitted in development.

The selected Auth0 application does not expose Device Authorization Grant.
User sign-in must therefore use Authorization Code with PKCE. The VS Code
client is a public client: it must not receive or store a client secret. The
redirect URI must be an exact, pre-registered loopback or approved extension
URI, and the authorization request must include a fresh `state` and PKCE
`code_challenge`. The resulting access token is still verified by
`OidcAuthenticator` before any database transaction.

Implicit Grant and Client Credentials are not part of the user-login design.
They must remain disabled for the public VS Code client; Client Credentials
belongs only to a separately controlled machine-to-machine application, if it
is needed at all.

Runtime configuration is environment-only: `TORION_OIDC_ISSUER`,
`TORION_OIDC_AUDIENCE`, `TORION_OIDC_JWKS_URL`,
`TORION_OIDC_TENANT_CLAIM` and `TORION_OIDC_LEEWAY_SECONDS`. The first three
are mandatory; the tenant claim defaults to `tenant_id`. Empty or non-HTTPS
configuration is rejected.

The application role can still set a PostgreSQL custom setting directly if it
has a direct database session. Therefore direct database access remains closed;
the production API connection must be the only application path.

The first HTTP boundary is intentionally small: `/healthz` is non-sensitive and
`/v1/auth/whoami` requires a Bearer access token. It returns only the verified
actor and tenant identifiers; it does not read or expose health records.

The database probe uses the OS `torion` account and PostgreSQL peer authentication
over the local Unix socket. It sets the tenant identifier with `SET LOCAL` and
returns only whether that tenant is registered, never a record count or health
content.

## Rollback

Disable the unconfigured API integration and revert the adapter/dependency
changes. Database RLS remains fail-closed and can be reverted only through a
reviewed migration.
