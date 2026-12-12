"""Data validation: raw -> validated + quarantine. Owner: Navaneeth.

Checks (all in PySpark), each bad row gets a `reason`:
  bad_field_count   line did not have 26 numbers
  null_key          unit or cycle missing
  null_values       any sensor / setting missing
  duplicate         same (unit_id, cycle) seen before (first copy is kept)
  out_of_range      a value outside config/sensor_ranges.yaml
Missing cycles (gaps in 1..max per engine) are FLAGGED in the report, not dropped:
the rolling windows still work, but the reader should know.

Good rows -> data/validated/, bad rows -> data/quarantine/, counts -> outputs/validation_report.json
"""
import json
from pathlib import Path

import yaml
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from src.common.logger import get_logger
from src.common.schema import OP_SETTINGS, SENSORS

VALUE_COLS = OP_SETTINGS + SENSORS


def load_ranges(path: Path) -> dict:
    if not Path(path).exists():
        return {}
    with open(path) as f:
        return {k: tuple(v) for k, v in (yaml.safe_load(f) or {}).items()}


def validate_df(df: DataFrame, ranges: dict) -> tuple[DataFrame, DataFrame]:
    """Split a raw readings DataFrame into (good, quarantined-with-reason)."""
    dup_rank = F.row_number().over(Window.partitionBy("unit_id", "cycle").orderBy(F.monotonically_increasing_id()))
    any_null = F.lit(False)
    for c in VALUE_COLS:
        any_null = any_null | F.col(c).isNull()
    out_of_range = F.lit(False)
    for c, (lo, hi) in ranges.items():
        if c in df.columns:
            out_of_range = out_of_range | (F.col(c) < lo) | (F.col(c) > hi)

    reasons = F.concat_ws(";", F.array(
        F.when(F.col("n_fields") != 26, F.lit("bad_field_count")),
        F.when(F.col("unit").isNull() | F.col("cycle").isNull(), F.lit("null_key")),
        F.when(any_null, F.lit("null_values")),
        F.when(F.col("dup_rank") > 1, F.lit("duplicate")),
        F.when(F.coalesce(out_of_range, F.lit(False)), F.lit("out_of_range")),
    ))
    checked = df.withColumn("dup_rank", dup_rank).withColumn("reason", reasons).drop("dup_rank")
    good = checked.filter(F.col("reason") == "").drop("reason", "n_fields")
    bad = checked.filter(F.col("reason") != "")
    return good, bad


def missing_cycle_report(good: DataFrame) -> DataFrame:
    """Engines whose cycles are not a complete run 1, 2, ..., max."""
    per_unit = good.groupBy("unit_id").agg(
        F.min("cycle").alias("first_cycle"), F.max("cycle").alias("last_cycle"),
        F.countDistinct("cycle").alias("n_cycles"))
    return per_unit.filter((F.col("first_cycle") != 1) | (F.col("n_cycles") != F.col("last_cycle")))


def run(spark: SparkSession, cfg: dict, logger=None) -> dict:
    logger = logger or get_logger()
    p = cfg["paths"]
    raw = spark.read.parquet(str(p["raw"]))
    ranges = load_ranges(p["sensor_ranges"])
    if not ranges:
        logger.warning("validate: no %s, range check skipped", p["sensor_ranges"])

    good, bad = validate_df(raw, ranges)
    good.write.mode("overwrite").partitionBy("dataset").parquet(str(p["validated"]))
    bad.write.mode("overwrite").parquet(str(p["quarantine"]))

    n_in, n_good = raw.count(), spark.read.parquet(str(p["validated"])).count()
    reasons = {r["reason"]: r["count"] for r in bad.groupBy("reason").count().collect()}
    gaps = [r["unit_id"] for r in missing_cycle_report(spark.read.parquet(str(p["validated"]))).collect()]
    report = {
        "rows_in": n_in, "rows_validated": n_good, "rows_quarantined": n_in - n_good,
        "quarantine_reasons": reasons, "engines_with_missing_cycles": gaps,
        "checks": {
            "schema (26 fields, keys present)": "pass" if not any(k in reasons for k in ("bad_field_count", "null_key")) else "fail",
            "no missing values": "pass" if "null_values" not in reasons else "fail",
            "no duplicate (unit, cycle)": "pass" if "duplicate" not in reasons else "fail",
            "values within sensor ranges": ("pass" if "out_of_range" not in reasons else "fail") if ranges else "skipped",
            "no missing cycles": "pass" if not gaps else "flagged",
        },
    }
    Path(p["metrics"]).parent.mkdir(parents=True, exist_ok=True)
    (Path(p["metrics"]).parent / "validation_report.json").write_text(json.dumps(report, indent=2))
    logger.info("validate: %d in, %d validated, %d quarantined %s, %d engines with gaps",
                n_in, n_good, n_in - n_good, reasons, len(gaps))
    return {"validated": n_good, "quarantined": n_in - n_good}
