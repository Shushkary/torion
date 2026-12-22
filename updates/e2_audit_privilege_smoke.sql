\set ON_ERROR_STOP on
-- Synthetic-only audit/least-privilege smoke test. Always rolled back.
begin;

select set_config(
    'torion.tenant_id',
    '00000000-0000-4000-8000-000000000001',
    true
);

insert into tenant (tenant_id, data_class)
values ('00000000-0000-4000-8000-000000000001', 'SYNTHETIC_DEV_ONLY');

insert into audit_event (
    event_id, tenant_id, actor_id, action, entity_type, entity_id,
    payload, occurred_at
)
values (
    '00000000-0000-4000-8000-000000000041',
    '00000000-0000-4000-8000-000000000001',
    'synthetic-actor', 'CREATE', 'synthetic', 'synthetic-entity',
    '{"synthetic": true}'::jsonb, timestamptz '2026-01-01 00:00:00+00'
);

do $do$
begin
    begin
        update audit_event
        set action = 'ALTERED'
        where event_id = '00000000-0000-4000-8000-000000000041';
        raise exception 'audit update was allowed';
    exception when insufficient_privilege then
        null;
    end;
end
$do$;

do $do$
begin
    begin
        delete from audit_event
        where event_id = '00000000-0000-4000-8000-000000000041';
        raise exception 'audit delete was allowed';
    exception when insufficient_privilege then
        null;
    end;
end
$do$;

rollback;
