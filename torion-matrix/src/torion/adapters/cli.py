import argparse
import json
import sys
from torion.adapters.storage.json_store import JsonObservationStore
from torion.adapters.importers.csv_staging import stage_csv
from torion.adapters.export.pdf_visit_summary import write_visit_summary_pdf
from torion.adapters.replay import replay_snapshot
from torion.adapters.manifest import write_snapshot_manifest
from torion.domain.observations import Observation
from torion.domain.staging import StagedObservation
from torion.kernel.passport import passport, trend
from torion.kernel.visit_summary import build_visit_summary


def _store(args):
    return JsonObservationStore(args.store)


def _observation_args(add_args, *, observation_id, provenance, method_status, verified):
    return Observation(
        id=observation_id,
        analyte=add_args.analyte,
        matrix=add_args.matrix,
        form=add_args.form,
        property=add_args.property,
        unit=add_args.unit,
        value=add_args.value,
        method_status=method_status,
        provenance=provenance,
        reference_lo=add_args.reference_lo,
        reference_hi=add_args.reference_hi,
        reference_policy=add_args.reference_policy,
        comparator=add_args.comparator,
        observed_at=add_args.observed_at,
        revision=add_args.revision,
        verified=verified,
        quality_ok=add_args.quality_ok,
        source_line=add_args.source_line,
    )


def _add(args):
    store = _store(args)
    observations = store.load()
    item = _observation_args(
        args,
        observation_id=args.id,
        provenance=args.provenance,
        method_status=args.method_status,
        verified=args.verified,
    )
    if any(
        existing.id == item.id and existing.revision == item.revision
        for existing in observations
    ):
        raise SystemExit("CONFLICT: observation id/revision already exists")
    store.save([*observations, item])
    print("\u0421\u043e\u0445\u0440\u0430\u043d\u0435\u043d\u043e:", item.id)
    return 0


def _stage(args):
    store = _store(args)
    staging = store.load_staging()
    if any(item.staging_id == args.staging_id for item in staging):
        raise ValueError("staging id already exists")
    fields = {
        name: getattr(args, name)
        for name in (
            "analyte",
            "matrix",
            "form",
            "property",
            "unit",
            "value",
            "reference_lo",
            "reference_hi",
            "reference_policy",
            "comparator",
            "observed_at",
            "revision",
            "quality_ok",
        )
    }
    record = StagedObservation(
        args.staging_id, args.source_file, args.source_line, fields
    )
    store.save_state(store.load(), [*staging, record])
    print(
        "\u0421\u043e\u0445\u0440\u0430\u043d\u0435\u043d\u043e \u0432 staging:",
        args.staging_id,
    )
    return 0


def _import_csv(args):
    count = stage_csv(args.csv, _store(args))
    print(f"Imported to staging: {count}")
    return 0


def _verify(args):
    if not args.confirm:
        raise ValueError("manual confirmation required: pass --confirm")
    store = _store(args)
    staging = store.load_staging()
    record = next(
        (item for item in staging if item.staging_id == args.staging_id), None
    )
    if record is None:
        raise ValueError("staging record not found")
    if record.status != "UNVERIFIED":
        raise ValueError("staging record is already verified")

    class Args:
        pass

    source = Args()
    for key, value in record.fields.items():
        setattr(source, key, value)
    source.source_line = f"{record.source_file}:{record.source_line}"
    item = _observation_args(
        source,
        observation_id=record.staging_id,
        provenance="SYNTHETIC_MANUAL_VERIFICATION",
        method_status="MANUALLY_VERIFIED",
        verified=True,
    )
    observations = store.load()
    if any(existing.id == item.id for existing in observations):
        raise ValueError("observation id already exists")
    updated = StagedObservation(
        record.staging_id,
        record.source_file,
        record.source_line,
        record.fields,
        "VERIFIED",
        args.verified_by,
    )
    store.save_state(
        [*observations, item],
        [updated if item.staging_id == record.staging_id else item for item in staging],
    )
    print(
        "\u041f\u0440\u043e\u0432\u0435\u0440\u0435\u043d\u043e \u0447\u0435\u043b\u043e\u0432\u0435\u043a\u043e\u043c:",
        item.id,
    )
    return 0


def _field_args(parser):
    parser.add_argument("--analyte", required=True)
    parser.add_argument("--matrix", required=True)
    parser.add_argument("--form", required=True)
    parser.add_argument("--property", default="concentration")
    parser.add_argument("--unit", required=True)
    parser.add_argument("--value")
    parser.add_argument("--reference-lo")
    parser.add_argument("--reference-hi")
    parser.add_argument(
        "--reference-policy", default="BOTH", choices=("BOTH", "ULN_ONLY", "LLN_ONLY")
    )
    parser.add_argument("--comparator", default="=", choices=("=", "<", ">"))
    parser.add_argument("--observed-at", required=True)
    parser.add_argument("--revision", type=int, default=1)
    parser.add_argument(
        "--quality-ok", action=argparse.BooleanOptionalAction, default=True
    )


def build_parser():
    parser = argparse.ArgumentParser(
        prog="torion", description="TORION MATRIX I1 offline CLI"
    )
    parser.add_argument("--store", default="data/synthetic_observations.json")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser(
        "add",
        help="\u0434\u043e\u0431\u0430\u0432\u0438\u0442\u044c \u043f\u0440\u043e\u0432\u0435\u0440\u0435\u043d\u043d\u043e\u0435 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u0435",
    )
    add.add_argument("--id", required=True)
    _field_args(add)
    add.add_argument("--method-status", default="VERIFIED")
    add.add_argument("--provenance", default="SYNTHETIC")
    add.add_argument("--verified", action=argparse.BooleanOptionalAction, default=True)
    add.add_argument("--source-line", default="synthetic fixture")

    stage = commands.add_parser(
        "stage",
        help="\u043f\u043e\u043c\u0435\u0441\u0442\u0438\u0442\u044c \u0441\u0442\u0440\u043e\u043a\u0443 \u0431\u043b\u0430\u043d\u043a\u0430 \u0432 staging",
    )
    stage.add_argument("--staging-id", required=True)
    stage.add_argument("--source-file", required=True)
    stage.add_argument("--source-line", required=True)
    _field_args(stage)

    import_csv = commands.add_parser(
        "import-csv", help="import CSV to unverified staging"
    )
    import_csv.add_argument("--csv", required=True)

    verify = commands.add_parser(
        "verify",
        help="\u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0434\u0438\u0442\u044c \u0441\u0442\u0440\u043e\u043a\u0443 \u0447\u0435\u043b\u043e\u0432\u0435\u043a\u043e\u043c",
    )
    verify.add_argument("--staging-id", required=True)
    verify.add_argument("--verified-by", required=True)
    verify.add_argument("--confirm", action="store_true")
    passport_command = commands.add_parser(
        "passport",
        help="\u043f\u0430\u0441\u043f\u043e\u0440\u0442 \u0437\u043d\u0430\u0447\u0435\u043d\u0438\u0439",
    )
    passport_command.add_argument("--json", action="store_true")
    trend_command = commands.add_parser(
        "trend",
        help="\u0434\u0438\u043d\u0430\u043c\u0438\u043a\u0430 \u0430\u043d\u0430\u043b\u0438\u0442\u0430",
    )
    trend_command.add_argument("--analyte", required=True)
    trend_command.add_argument("--json", action="store_true")
    staging_command = commands.add_parser(
        "staging", help="\u043f\u043e\u043a\u0430\u0437\u0430\u0442\u044c staging"
    )
    staging_command.add_argument("--json", action="store_true")
    report = commands.add_parser(
        "report", help="офлайн-сводка фактов для визита к врачу"
    )
    report.add_argument("--from-date")
    report.add_argument("--to-date")
    report.add_argument("--format", choices=("json", "pdf"), default="json")
    report.add_argument("--output", default="output/pdf/visit-summary.pdf")
    replay = commands.add_parser(
        "replay", help="воспроизвести synthetic snapshot по манифесту"
    )
    replay.add_argument("--manifest", required=True)
    manifest = commands.add_parser(
        "manifest", help="создать манифест synthetic snapshot"
    )
    manifest.add_argument("--snapshot", required=True)
    manifest.add_argument("--output", required=True)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "add":
            return _add(args)
        if args.command == "stage":
            return _stage(args)
        if args.command == "import-csv":
            return _import_csv(args)
        if args.command == "verify":
            return _verify(args)
        store = _store(args)
        if args.command == "report":
            summary = build_visit_summary(
                store.load(), from_date=args.from_date, to_date=args.to_date
            )
            if args.format == "pdf":
                output = write_visit_summary_pdf(summary, args.output)
                print(output)
            else:
                print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 0
        if args.command == "replay":
            print(
                json.dumps(replay_snapshot(args.manifest), ensure_ascii=False, indent=2)
            )
            return 0
        if args.command == "manifest":
            print(write_snapshot_manifest(args.snapshot, args.output))
            return 0
        if args.command == "staging":
            payload = {"staging": [item.as_dict() for item in store.load_staging()]}
        else:
            observations = store.load()
            payload = (
                passport(observations)
                if args.command == "passport"
                else trend(observations, args.analyte)
            )
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"\u041e\u0442\u043a\u0430\u0437: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
