\set ON_ERROR_STOP on
-- Synthetic-only consent smoke test. The transaction is always rolled back.
begin;

select set_config(
    'torion.tenant_id',
    '00000000-0000-4000-8000-000000000001',
    true
);

insert into tenant (tenant_id, data_class)
values ('00000000-0000-4000-8000-000000000001', 'SYNTHETIC_DEV_ONLY');

insert into subject (subject_id, tenant_id, pseudonym)
values (
    '00000000-0000-4000-8000-000000000011',
    '00000000-0000-4000-8000-000000000001',
    'synthetic-subject-001'
);

insert into consent (
    consent_id, tenant_id, subject_id, purpose, status, granted_at, revision
)
values (
    '00000000-0000-4000-8000-000000000031',
    '00000000-0000-4000-8000-000000000001',
    '00000000-0000-4000-8000-000000000011',
    'RESEARCH', 'ACTIVE', timestamptz '2026-01-01 00:00:00+00', 1
);

do $do$
begin
    if not exists (
        select 1 from consent
        where consent_id = '00000000-0000-4000-8000-000000000031'
          and status = 'ACTIVE'
    ) then
        raise exception 'active consent was not created';
    end if;
end
$do$;

update consent
set status = 'REVOKED', revoked_at = timestamptz '2026-01-02 00:00:00+00'
where consent_id = '00000000-0000-4000-8000-000000000031';

do $do$
begin
    if not exists (
        select 1 from consent
        where consent_id = '00000000-0000-4000-8000-000000000031'
          and status = 'REVOKED'
          and revoked_at is not null
    ) then
        raise exception 'consent revocation failed';
    end if;
end
$do$;

do $do$
begin
    begin
        insert into consent (
            consent_id, tenant_id, subject_id, purpose, status,
            granted_at, revision
        ) values (
            '00000000-0000-4000-8000-000000000032',
            '00000000-0000-4000-8000-000000000001',
            '00000000-0000-4000-8000-000000000011',
            'CLINICAL', 'ACTIVE', now(), 1
        );
        raise exception 'clinical consent was accepted';
    exception when check_violation then
        null;
    end;
end
$do$;

rollback;
