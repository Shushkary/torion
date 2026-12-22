\set ON_ERROR_STOP on
-- Synthetic-only RLS smoke test. The transaction is always rolled back.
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

insert into observation (
    observation_id, tenant_id, subject_id, analyte, matrix, form, property,
    unit, value, method_status, provenance, reference_lo, reference_hi,
    reference_policy, comparator, observed_at, revision, verified, quality_ok,
    source_line
)
values (
    '00000000-0000-4000-8000-000000000021',
    '00000000-0000-4000-8000-000000000001',
    '00000000-0000-4000-8000-000000000011',
    'synthetic-analyte', 'synthetic-matrix', 'synthetic-form',
    'synthetic-property', 'synthetic-unit', 1, 'synthetic', 'synthetic-test',
    0, 2, 'synthetic-only', '=', date '2026-01-01', 1, true, true,
    'synthetic'
);

do $do$
begin
    if (select count(*) from observation) <> 1 then
        raise exception 'RLS same-tenant read failed';
    end if;
end
$do$;

select set_config(
    'torion.tenant_id',
    '00000000-0000-4000-8000-000000000002',
    true
);

do $do$
begin
    if (select count(*) from observation) <> 0 then
        raise exception 'RLS cross-tenant read leaked rows';
    end if;
end
$do$;

rollback;
