"""Spark feature engineering: RUL labels + rolling sensor features per engine. Owner: Monisha.

Input : data/validated/readings.parquet  (+ data/raw/test_rul.parquet)
Output: data/curated/features.parquet       (contract C2, one row per engine per cycle)
        data/curated/asset_summary.parquet  (contract C3, one row per engine)

This is the project's main Spark workload. The key idea: a window
partitioned by unit_id and ordered by cycle, so every rolling number is
computed inside one engine's history and never mixes two engines.
"""
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from src.common.logger import get_logger


def add_rul_labels(df: DataFrame, rul_cap: int, horizon: int, test_rul: DataFrame | None = None) -> DataFrame:
    """Add rul (remaining useful life, capped) and fail_within_h (0/1).

    Train engines run to failure, so RUL = last cycle - current cycle.
    Test engines stop early; RUL_FD00x.txt gives the true RUL after their last cycle,
    so RUL = rul_at_last_cycle + (last cycle - current cycle).
    """
    w_unit = Window.partitionBy("unit_id")
    df = df.withColumn("max_cycle", F.max("cycle").over(w_unit))
    if test_rul is not None:
        df = df.join(test_rul.select("unit_id", "rul_at_last_cycle"), on="unit_id", how="left")
    else:
        df = df.withColumn("rul_at_last_cycle", F.lit(None).cast("int"))

    raw_rul = F.when(F.col("split") == "train", F.col("max_cycle") - F.col("cycle")).otherwise(
        F.col("rul_at_last_cycle") + F.col("max_cycle") - F.col("cycle")
    )
    df = df.withColumn("rul_uncapped", raw_rul.cast("int"))
    df = df.withColumn("rul", F.least(F.col("rul_uncapped"), F.lit(rul_cap)))
    df = df.withColumn(
        "fail_within_h",
        F.when(F.col("rul_uncapped").isNull(), F.lit(None)).otherwise((F.col("rul_uncapped") <= horizon).cast("int")),
    )
    # cycle_norm leaks the answer (it needs the engine's last cycle): keep it for analysis only, never as a model input.
    df = df.withColumn("cycle_norm", F.col("cycle") / F.col("max_cycle"))
    return df.drop("rul_at_last_cycle")


def add_rolling_features(df: DataFrame, sensors: list[str], windows: list[int]) -> DataFrame:
    """For each sensor and window size N, add rolling mean, std and slope over the last N cycles.

    All new columns are built in ONE select (not a withColumn loop), which keeps the
    Spark plan small even with 14 sensors x 3 windows x 3 stats = 126 columns.
    """
    new_cols = []
    for n in windows:
        w = Window.partitionBy("unit_id").orderBy("cycle").rowsBetween(-(n - 1), 0)
        for s in sensors:
            new_cols.append(F.avg(s).over(w).alias(f"{s}_mean_w{n}"))
            # std of a single reading is undefined -> treat as 0 at the start of an engine's life
            new_cols.append(F.coalesce(F.stddev_samp(s).over(w), F.lit(0.0)).alias(f"{s}_std_w{n}"))
            # least-squares slope of sensor vs cycle inside the window = cov(cycle, s) / var(cycle)
            slope = F.covar_pop("cycle", s).over(w) / F.var_pop("cycle").over(w)
            new_cols.append(F.coalesce(slope, F.lit(0.0)).alias(f"{s}_slope_w{n}"))
    return df.select("*", *new_cols)


def build_asset_summary(features: DataFrame, sensors: list[str], trend_window: int) -> DataFrame:
    """One row per engine: its latest cycle, reading count, latest sensor values and trends."""
    latest = Window.partitionBy("unit_id").orderBy(F.col("cycle").desc())
    counts = features.groupBy("unit_id").agg(F.count("*").alias("n_readings"))
    last = (
        features.withColumn("rn", F.row_number().over(latest))
        .filter("rn = 1")
        .select(
            "unit_id",
            "dataset",
            "split",
            F.col("cycle").alias("last_cycle"),
            *sensors,
            *[f"{s}_slope_w{trend_window}" for s in sensors],
        )
    )
    return last.join(counts, on="unit_id")


def degradation_by_dataset(spark: SparkSession, features: DataFrame, sensor: str, trend_window: int) -> DataFrame:
    """A Spark SQL example for the report/viva: average trend of one sensor near end of life, per dataset."""
    features.createOrReplaceTempView("features")
    return spark.sql(
        f"""
        SELECT dataset,
               COUNT(DISTINCT unit_id)                       AS engines,
               ROUND(AVG({sensor}_slope_w{trend_window}), 5) AS avg_slope_last_30_cycles
        FROM features
        WHERE split = 'train' AND rul_uncapped <= 30
        GROUP BY dataset
        ORDER BY dataset
        """
    )


def run(spark: SparkSession, cfg: dict, logger=None) -> dict:
    logger = logger or get_logger()
    p, fcfg, lcfg = cfg["paths"], cfg["features"], cfg["labels"]
    df = spark.read.parquet(str(p["validated"]))
    test_rul = spark.read.parquet(str(p["test_rul"])) if p["test_rul"].exists() else None

    sensors, windows = fcfg["kept_sensors"], fcfg["windows"]
    df = add_rul_labels(df, lcfg["rul_cap"], lcfg["horizon"], test_rul)
    df = add_rolling_features(df, sensors, windows)
    df.write.mode("overwrite").partitionBy("dataset").parquet(str(p["features"]))

    features = spark.read.parquet(str(p["features"]))
    trend_w = max(windows)
    build_asset_summary(features, sensors, trend_w).write.mode("overwrite").parquet(str(p["asset_summary"]))

    n_rows, n_units = features.count(), features.select("unit_id").distinct().count()
    logger.info("features: %d rows, %d engines, %d feature columns", n_rows, n_units, len(features.columns))
    for row in degradation_by_dataset(spark, features, sensors[0], trend_w).collect():
        logger.info("features: SQL check %s", row.asDict())
    return {"rows": n_rows, "engines": n_units}
