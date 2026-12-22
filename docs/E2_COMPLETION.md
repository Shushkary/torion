# E2 completion record

## Scope

E2 is deployed for synthetic development data only. It provides PostgreSQL
persistence, consent constraints, least-privilege access, tenant RLS and an
OIDC verification boundary. It does not provide diagnosis, clinical advice,
real health-data processing or automated lab orders.

## Applied and verified

- PostgreSQL database: `torion_matrix`.
- Application role: `torion`.
- Migrations: `001_e2_core.sql`, `002_e2_least_privilege.sql`,
  `003_e2_tenant_rls.sql`.
- PostgreSQL binds to localhost only.
- API binds to `127.0.0.1:8091` only.
- Tenant context is transaction-scoped with `SET LOCAL`.
- Requests without a valid Bearer token return `401`.
- Requests without tenant context return zero rows under RLS.
- `scripts/e2_rls_smoke.sql` verifies same-tenant visibility and cross-tenant
  invisibility, then rolls back the synthetic transaction.
- `scripts/e2_consent_smoke.sql` verifies active consent, revocation and
  rejection of `CLINICAL`, then rolls back the synthetic transaction.
- `scripts/e2_audit_privilege_smoke.sql` verifies audit insertion and rejects
  audit update/delete for the application role, then rolls back.
- Auth0 claims are verified before opening the database transaction.
- Synthetic-only scope is preserved; no real health data was inserted.

## Tests actually run

On the VM:

- `ruff check src tests` — passed.
- `ruff format --check src tests` — passed.
- `mypy src` — passed.
- `pytest` — 46 passed.
- systemd service — active.

## Remaining gate

Complete Authorization Code + PKCE transport only after registering an exact
redirect URI. Keep the application as a public client without a client secret.
Provisioning a user `tenant_id` claim requires an explicit reviewed mapping;
the API must fail closed when it is absent or not a UUID.
