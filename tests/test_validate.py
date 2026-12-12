"""Data-quality tests. Owner: Navaneeth."""
from pyspark.sql.types import DoubleType, IntegerType, StringType, StructField, StructType

from src.common.schema import OP_SETTINGS, RAW_COLUMNS, SENSORS
from src.quality.validate import missing_cycle_report, validate_df

RANGES = {"s2": (640.0, 646.0)}


def _rows(spark, rows):
    """rows: list of (unit, cycle, s2, n_fields) -> a raw-shaped DataFrame."""
    data = []
    for unit, cycle, s2, n in rows:
        vals = {c: 1.0 for c in OP_SETTINGS + SENSORS}
        vals["s2"] = s2
        data.append(("FD001", f"FD001_train_{unit}", unit, cycle, "train", n, *[vals[c] for c in RAW_COLUMNS[2:]]))
    # explicit schema, so a row with a missing (None) value still has a known column type
    schema = StructType(
        [StructField(c, StringType()) for c in ("dataset", "unit_id")]
        + [StructField(c, IntegerType()) for c in ("unit", "cycle")]
        + [StructField("split", StringType()), StructField("n_fields", IntegerType())]
        + [StructField(c, DoubleType()) for c in RAW_COLUMNS[2:]])
    return spark.createDataFrame(data, schema)


def test_clean_data_passes_untouched(spark):
    df = _rows(spark, [(1, 1, 642.0, 26), (1, 2, 642.5, 26), (2, 1, 643.0, 26)])
    good, bad = validate_df(df, RANGES)
    assert good.count() == 3 and bad.count() == 0
    assert "reason" not in good.columns and "n_fields" not in good.columns


def test_duplicate_goes_to_quarantine_first_copy_kept(spark):
    df = _rows(spark, [(1, 1, 642.0, 26), (1, 1, 642.0, 26), (1, 2, 642.5, 26)])
    good, bad = validate_df(df, RANGES)
    assert good.count() == 2
    assert [r["reason"] for r in bad.collect()] == ["duplicate"]


def test_out_of_range_and_bad_line_caught(spark):
    df = _rows(spark, [(1, 1, 999.0, 26), (1, 2, 642.0, 6)])
    reasons = sorted(r["reason"] for r in validate_df(df, RANGES)[1].collect())
    assert reasons == ["bad_field_count", "out_of_range"]


def test_missing_value_caught(spark):
    df = _rows(spark, [(1, 1, None, 26)])
    assert validate_df(df, RANGES)[1].first()["reason"] == "null_values"


def test_cycle_gap_flagged_not_dropped(spark):
    df = _rows(spark, [(1, 1, 642.0, 26), (1, 2, 642.0, 26), (1, 4, 642.0, 26), (2, 1, 642.0, 26)])
    good, _ = validate_df(df, RANGES)
    assert good.count() == 4                                   # kept
    assert [r["unit_id"] for r in missing_cycle_report(good).collect()] == ["FD001_train_1"]
