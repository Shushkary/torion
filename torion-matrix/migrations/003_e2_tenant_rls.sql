-- TORION MATRIX E2 tenant isolation for the application role.
-- The session setting is a routing boundary, not an authentication mechanism.
-- A trusted application/auth layer must set torion.tenant_id after authentication.

begin;

alter table tenant enable row level security;
alter table subject enable row level security;
alter table consent enable row level security;
alter table observation enable row level security;
alter table audit_event enable row level security;

create policy tenant_isolation_select on tenant
    for select to torion
    using (tenant_id = current_setting('torion.tenant_id', true)::uuid);
create policy tenant_isolation_insert on tenant
    for insert to torion
    with check (tenant_id = current_setting('torion.tenant_id', true)::uuid);

create policy subject_isolation on subject
    for all to torion
    using (tenant_id = current_setting('torion.tenant_id', true)::uuid)
    with check (tenant_id = current_setting('torion.tenant_id', true)::uuid);
create policy consent_isolation on consent
    for all to torion
    using (tenant_id = current_setting('torion.tenant_id', true)::uuid)
    with check (tenant_id = current_setting('torion.tenant_id', true)::uuid);
create policy observation_isolation on observation
    for all to torion
    using (tenant_id = current_setting('torion.tenant_id', true)::uuid)
    with check (tenant_id = current_setting('torion.tenant_id', true)::uuid);
create policy audit_isolation on audit_event
    for all to torion
    using (tenant_id = current_setting('torion.tenant_id', true)::uuid)
    with check (tenant_id = current_setting('torion.tenant_id', true)::uuid);

commit;
