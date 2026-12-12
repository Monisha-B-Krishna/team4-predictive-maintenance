"""Data profiling -> outputs/data_quality_report.json. Owner: Navaneeth.

Per dataset and column: count, nulls, min, max, mean, std, and a near_constant flag.
Near-constant sensors carry no information about wear, so config.yaml leaves them out.
Also merges the validation counts so the app's Data Status page has one file to read.

    python -m src.quality.profile                  # runs after validate (also a pipeline step)
    python -m src.quality.profile --write-ranges   # regenerate config/sensor_ranges.yaml from raw data
"""
import argparse
import json
from pathlib import Path

import yaml
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.common.logger import get_logger
from src.common.schema import OP_SETTINGS, SENSORS

NEAR_CONSTANT_STD = 0.01


def column_stats(df, cols) -> dict:
    aggs = []
    for c in cols:
        aggs += [F.count(c).alias(f"{c}__count"), F.sum(F.col(c).isNull().cast("int")).alias(f"{c}__nulls"),
                 F.min(c).alias(f"{c}__min"), F.max(c).alias(f"{c}__max"),
                 F.avg(c).alias(f"{c}__mean"), F.stddev(c).alias(f"{c}__std")]
    out = {}
    for row in df.groupBy("dataset").agg(*aggs).collect():
        d = row.asDict()
        out[d["dataset"]] = {
            c: {k: (round(d[f"{c}__{k}"], 5) if isinstance(d[f"{c}__{k}"], float) else d[f"{c}__{k}"])
                for k in ("count", "nulls", "min", "max", "mean", "std")} for c in cols}
        for c in cols:
            out[d["dataset"]][c]["near_constant"] = bool((d[f"{c}__std"] or 0) < NEAR_CONSTANT_STD)
    return out


def write_ranges(spark: SparkSession, cfg: dict, margin: float = 0.10) -> dict:
    """Valid range per column = observed min/max on the raw data, widened by 10% of the spread."""
    raw = spark.read.parquet(str(cfg["paths"]["raw"]))
    cols = OP_SETTINGS + SENSORS
    row = raw.agg(*[F.min(c).alias(f"{c}_lo") for c in cols], *[F.max(c).alias(f"{c}_hi") for c in cols]).first()
    ranges = {}
    for c in cols:
        lo, hi = row[f"{c}_lo"], row[f"{c}_hi"]
        pad = max((hi - lo) * margin, 1e-3)
        ranges[c] = [round(lo - pad, 4), round(hi + pad, 4)]
    Path(cfg["paths"]["sensor_ranges"]).write_text(
        "# Valid value range per column (observed min/max + 10% margin). Written by profile.py --write-ranges.\n"
        + yaml.safe_dump(ranges, sort_keys=False, default_flow_style=None))
    return ranges


def run(spark: SparkSession, cfg: dict, logger=None) -> dict:
    logger = logger or get_logger()
    p = cfg["paths"]
    df = spark.read.parquet(str(p["validated"]))
    stats = column_stats(df, OP_SETTINGS + SENSORS)
    near_constant = sorted({c for ds in stats.values() for c, s in ds.items() if s["near_constant"] and c in SENSORS},
                           key=lambda s: int(s[1:]))
    informative = [s for s in SENSORS if s not in near_constant]
    val_path = Path(p["metrics"]).parent / "validation_report.json"
    validation = json.loads(val_path.read_text()) if val_path.exists() else {}
    report = {
        **validation,
        "engines": {r["dataset"]: r["n"] for r in df.groupBy("dataset").agg(F.countDistinct("unit_id").alias("n")).collect()},
        "near_constant_sensors": near_constant,
        "recommended_kept_sensors": informative,
        "kept_sensors_in_config": cfg["features"]["kept_sensors"],
        "column_stats": stats,
    }
    Path(p["data_quality_report"]).write_text(json.dumps(report, indent=2))
    logger.info("profile: near-constant sensors %s; recommended to keep %s", near_constant, informative)
    return {"near_constant": len(near_constant), "kept": len(informative)}


if __name__ == "__main__":
    from src.common.config import load_config
    from src.common.spark_session import get_spark

    ap = argparse.ArgumentParser()
    ap.add_argument("--write-ranges", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    spark = get_spark(cfg=cfg)
    if a.write_ranges:
        print(write_ranges(spark, cfg))
    else:
        run(spark, cfg, get_logger(log_file=cfg["paths"]["log"]))
