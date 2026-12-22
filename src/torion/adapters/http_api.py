import os

from fastapi import FastAPI, Header, HTTPException
import psycopg

from torion.adapters.auth.oidc import OidcAuthenticator, OidcConfig
from torion.adapters.auth.postgres_context import tenant_transaction


def _extract_bearer_token(authorization: str | None) -> str:
    if authorization is None:
        raise HTTPException(status_code=401, detail="bearer token is required")
    scheme, separator, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not separator or not token.strip():
        raise HTTPException(status_code=401, detail="invalid bearer authorization")
    return token.strip()


def create_app(authenticator: OidcAuthenticator | None = None) -> FastAPI:
    configured_authenticator = authenticator or OidcAuthenticator(
        OidcConfig.from_environment()
    )
    app = FastAPI(title="TORION Matrix API", version="0.1.0")

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "service": "torion-matrix-api"}

    @app.get("/v1/auth/whoami")
    def whoami(authorization: str | None = Header(default=None)) -> dict[str, str]:
        token = _extract_bearer_token(authorization)
        try:
            principal = configured_authenticator.authenticate(token)
        except ValueError as exc:
            raise HTTPException(status_code=401, detail="invalid access token") from exc
        return {"actor_id": principal.actor_id, "tenant_id": principal.tenant_id}

    @app.get("/v1/auth/db-context")
    def db_context(
        authorization: str | None = Header(default=None),
    ) -> dict[str, object]:
        token = _extract_bearer_token(authorization)
        try:
            principal = configured_authenticator.authenticate(token)
        except ValueError as exc:
            raise HTTPException(status_code=401, detail="invalid access token") from exc

        dsn = os.environ.get("TORION_PG_DSN", "dbname=torion_matrix")
        try:
            with psycopg.connect(dsn) as connection:
                with tenant_transaction(connection, principal):
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "select exists(select 1 from tenant where tenant_id = %s)",
                            (principal.tenant_id,),
                        )
                        row = cursor.fetchone()
                        registered = bool(row[0]) if row is not None else False
        except psycopg.Error as exc:
            raise HTTPException(status_code=503, detail="database unavailable") from exc
        return {"tenant_id": principal.tenant_id, "tenant_registered": registered}

    return app
