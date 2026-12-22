# E1 completion record

## Rationale and source

E1 реализован по утверждённой архитектуре TORION MATRIX v1.1, ADR-001--004 и
ограничениям `AGENTS.md`. Контур остаётся локальным, offline и synthetic-only.

## Scope delivered

- каноническое `Observation` с provenance, reference, revision и quality flags;
- интервальная классификация с явными статусами и отказами;
- CSV/manual staging и human verification;
- JSON store с запретом scope, отличного от `SYNTHETIC_DEV_ONLY`;
- facts-only report в JSON/PDF;
- snapshot manifest и digest-checked replay;
- CLI help, negative cases и golden coverage;
- CI gate: ruff, format, mypy, pytest и reference suite.

## Verification actually run

- pytest: 31 passed;
- ruff check: passed;
- ruff format --check: passed;
- mypy: passed for 22 source files;
- kernel reference: 66/66;
- CLI smoke: `manifest -> replay`, `stage -> verify -> passport`, `report -> PDF`;
- PDF rendered to PNG and visually inspected.

## Risks and explicit non-goals

- `.pytest_cache` cannot be written in the managed workspace; tests pass using
  the project-local temporary directory, with only cache warnings.
- PDF export depends on ReportLab and a local Noto Sans font.
- No real health data, network, database, LLM, web UI, ACL/tenant isolation,
  clinical conclusion, dosage, product recommendation or automated lab order.
- E2+ work (Postgres, consent/auth, web review, production security and signed
  release bundles) is not part of this epic.

## Migration and rollback

Existing JSON stores without `data_class=SYNTHETIC_DEV_ONLY` are refused rather
than silently migrated. Rollback is deleting the new adapter/CLI entry points
and restoring the prior code revision; no destructive data migration was used.

## Review gate

E1 is ready for review as an offline synthetic prototype. Promotion to E2
requires an explicit scope decision and separate architecture/security review.
