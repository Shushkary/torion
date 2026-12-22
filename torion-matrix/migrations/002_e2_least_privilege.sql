-- TORION MATRIX E2 least-privilege grants.
-- Apply only to the dedicated torion_matrix database.

begin;

revoke all on schema public from public;
revoke create on schema public from torion;
grant usage on schema public to torion;

revoke all privileges on all tables in schema public from public;
revoke all privileges on all tables in schema public from torion;

grant select, insert on tenant, subject, consent, observation, audit_event to torion;
grant update (status, revoked_at) on consent to torion;

-- New tables must receive an explicit reviewed grant; do not broaden access by default.
alter default privileges for role postgres in schema public
    revoke all on tables from public;
alter default privileges for role postgres in schema public
    revoke all on tables from torion;

commit;
