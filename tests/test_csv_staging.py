import pytest
from torion.adapters.importers.csv_staging import stage_csv
from torion.adapters.storage.json_store import JsonObservationStore

HEADER = "analyte,matrix,form,unit,value,reference_lo,reference_hi,reference_policy,comparator,observed_at,property,revision,quality_ok\n"
ROW = "ALT,serum,liquid,U/L,40,,41,ULN_ONLY,=,2026-01-01,concentration,1,true\n"


def test_csv_rows_are_unverified(tmp_path):
    source = tmp_path / "synthetic.csv"
    source.write_text(HEADER + ROW, encoding="utf-8")
    store = JsonObservationStore(tmp_path / "store.json")
    assert stage_csv(source, store) == 1
    staged = store.load_staging()
    assert staged[0].status == "UNVERIFIED"
    assert staged[0].source_file == "synthetic.csv"
    assert staged[0].source_line == "2"


def test_csv_requires_contract_headers(tmp_path):
    source = tmp_path / "bad.csv"
    source.write_text("analyte,matrix\nALT,serum\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing columns"):
        stage_csv(source, JsonObservationStore(tmp_path / "store.json"))


def test_csv_import_is_atomic_when_a_later_row_is_invalid(tmp_path):
    source = tmp_path / "batch.csv"
    source.write_text(
        HEADER
        + ROW
        + "AST,serum,liquid,U/L,not-a-number,,41,ULN_ONLY,=,2026-01-02,concentration,1,maybe\n",
        encoding="utf-8",
    )
    store = JsonObservationStore(tmp_path / "store.json")
    with pytest.raises(ValueError, match="quality_ok"):
        stage_csv(source, store)
    assert store.load_staging() == []


def test_csv_import_rejects_duplicate_staging_record(tmp_path):
    source = tmp_path / "synthetic.csv"
    source.write_text(HEADER + ROW, encoding="utf-8")
    store = JsonObservationStore(tmp_path / "store.json")
    assert stage_csv(source, store) == 1
    with pytest.raises(ValueError, match="already exists"):
        stage_csv(source, store)
