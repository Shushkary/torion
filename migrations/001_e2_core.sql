-- TORION MATRIX E2 core schema. PostgreSQL 15+.
-- Synthetic/dev only until consent, tenant isolation and security review pass.

create table if not exists tenant (
    tenant_id uuid primary key,
    data_class text not null check (data_class = 'SYNTHETIC_DEV_ONLY'),
    created_at timestamptz not null default now()
);

create table if not exists subject (
    subject_id uuid primary key,
    tenant_id uuid not null references tenant(tenant_id),
    pseudonym text not null,
    unique (tenant_id, pseudonym)
);

create table if not exists consent (
    consent_id uuid primary key,
    tenant_id uuid not null references tenant(tenant_id),
    subject_id uuid not null references subject(subject_id),
    purpose text not null check (purpose in ('INFORMATIONAL', 'RESEARCH')),
    status text not null check (status in ('ACTIVE', 'REVOKED', 'EXPIRED')),
    granted_at timestamptz not null,
    revoked_at timestamptz,
    revision integer not null check (revision > 0),
    unique (tenant_id, subject_id, purpose, revision)
);

create table if not exists observation (
    observation_id uuid primary key,
    tenant_id uuid not null references tenant(tenant_id),
    subject_id uuid not null references subject(subject_id),
    analyte text not null,
    matrix text not null,
    form text not null,
    property text not null,
    unit text not null,
    value numeric,
    method_status text not null,
    provenance text not null,
    reference_lo numeric,
    reference_hi numeric,
    reference_policy text not null,
    comparator text not null check (comparator in ('=', '<', '>')),
    observed_at date not null,
    revision integer not null check (revision > 0),
    verified boolean not null,
    quality_ok boolean not null,
    source_line text not null,
    unique (tenant_id, observation_id, revision)
);

create table if not exists audit_event (
    event_id uuid primary key,
    tenant_id uuid not null references tenant(tenant_id),
    actor_id text not null,
    action text not null,
    entity_type text not null,
    entity_id text not null,
    payload jsonb not null,
    occurred_at timestamptz not null
);

create index if not exists observation_subject_date_idx
    on observation (tenant_id, subject_id, observed_at);
create index if not exists audit_entity_idx
    on audit_event (tenant_id, entity_type, entity_id);
