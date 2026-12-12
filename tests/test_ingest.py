"""Unit tests for ingestion. Owner: Monisha."""
from src.common.schema import RAW_COLUMNS
from src.ingestion.ingest import parse_cmapss_text, parse_test_rul


def _line(unit, cycle):
    vals = [unit, cycle, -0.0007, -0.0004, 100.0] + [500.0 + i for i in range(21)]
    return " ".join(str(v) for v in vals) + "  \n"  # C-MAPSS lines end with trailing spaces


def test_parse_types_columns_and_unit_id(spark, tmp_path):
    f = tmp_path / "train_FD001.txt"
    f.write_text(_line(1, 1) + _line(1, 2) + _line(2, 1) + "\n")  # includes a blank line
    df = parse_cmapss_text(spark, f, "FD001", "train")
    rows = df.orderBy("unit", "cycle").collect()

    assert len(rows) == 3                                   # blank line skipped
    assert set(RAW_COLUMNS) <= set(df.columns)
    assert dict(df.dtypes)["cycle"] == "int" and dict(df.dtypes)["s21"] == "double"
    assert rows[0]["unit_id"] == "FD001_train_1" and rows[2]["unit_id"] == "FD001_train_2"
    assert all(r["n_fields"] == 26 for r in rows)
    assert rows[0]["s1"] == 500.0 and rows[0]["s21"] == 520.0


def test_short_line_is_kept_for_validation(spark, tmp_path):
    f = tmp_path / "train_FD001.txt"
    f.write_text("1 1 0.0 0.0 100.0 500.0\n")              # only 6 fields
    row = parse_cmapss_text(spark, f, "FD001", "train").collect()[0]
    assert row["n_fields"] == 6 and row["s21"] is None      # validation decides, not ingest


def test_test_rul_maps_line_number_to_unit(spark, tmp_path):
    f = tmp_path / "RUL_FD001.txt"
    f.write_text("112\n98\n")
    rows = {r["unit_id"]: r["rul_at_last_cycle"] for r in parse_test_rul(spark, f, "FD001").collect()}
    assert rows == {"FD001_test_1": 112, "FD001_test_2": 98}
