# ADR-005: E2 PostgreSQL and consent boundary

## Status

Implemented for synthetic development data; production approval remains
blocked on a security review and a real user-login smoke test.

## Decision

E2 uses PostgreSQL as the persistence target. The first migration keeps the
development scope explicitly `SYNTHETIC_DEV_ONLY` and stores tenant, pseudonymous
subject, consent, observation and audit-event records. Consent purposes are
limited to `INFORMATIONAL` and `RESEARCH`; `CLINICAL` is not an allowed value.

Access roles are explicit (`OPERATOR`, `VERIFIER`, `RESEARCHER`, `REVIEWER`) and
are domain records, not an authentication implementation. Authentication,
password/token handling, tenant isolation enforcement and production ACLs require
an integration security review.

## Rationale

The schema creates a narrow E2 boundary while preserving the inward dependency
rule: domain records do not import PostgreSQL, network libraries or framework
code. PostgreSQL is deployed as a separate `torion_matrix` database, with a
least-privilege `torion` role, tenant RLS and transaction-scoped
`torion.tenant_id`.

## Scope and rollback

Implemented now: SQL migrations 001-003, domain validation, OIDC verification,
tenant transaction context, HTTP authentication boundary and negative tests.
The deployed service uses localhost-only PostgreSQL access and does not expose
health records. Rollback is a reviewed service/config rollback followed by a
reviewed migration rollback; no destructive rollback is automated.

## Open gate

The following remain explicitly open: provider-specific Authorization Code +
PKCE transport, exact redirect registration, user-to-tenant provisioning and
production security review. Device Flow is not available for the selected
Auth0 application. No clinical mode or real health data is activated.
