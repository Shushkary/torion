from collections.abc import Iterator
from contextlib import contextmanager

from psycopg import Connection

from torion.adapters.auth.oidc import AuthenticatedPrincipal


@contextmanager
def tenant_transaction(
    connection: Connection[object], principal: AuthenticatedPrincipal
) -> Iterator[Connection[object]]:
    """Set tenant context only for one transaction, then clear it on exit."""
    with connection.transaction():
        with connection.cursor() as cursor:
            cursor.execute(
                "select set_config('torion.tenant_id', %s, true)",
                (principal.tenant_id,),
            )
        yield connection
