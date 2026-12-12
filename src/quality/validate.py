"""Data validation: raw -> validated + quarantine. Owner: Navaneeth.

TODO (Navaneeth) — replace the pass-through below with real checks, in PySpark:
  1. schema: n_fields == 26 and no nulls in unit/cycle
  2. duplicates on (unit_id, cycle)
  3. out-of-range sensor values, using SENSOR_RANGES in src/common/schema.py
  4. missing cycles (gaps in 1..max cycle per unit_id) -> flag, don't drop
Good rows -> cfg["paths"]["validated"]; bad rows -> cfg["paths"]["quarantine"] with a `reason` column.
Return counts so the pipeline log shows them. Tests go in tests/test_validate.py.

Until then this step only drops the helper column and copies rows through,
so the rest of the pipeline can run.
"""
from pyspark.sql import SparkSession

from src.common.logger import get_logger


def run(spark: SparkSession, cfg: dict, logger=None) -> dict:
    logger = logger or get_logger()
    p = cfg["paths"]
    df = spark.read.parquet(str(p["raw"]))
    df = df.drop("n_fields")
    df.write.mode("overwrite").partitionBy("dataset").parquet(str(p["validated"]))
    n = df.count()
    logger.warning("validate: PLACEHOLDER, no checks yet (Navaneeth). Passed %d rows through.", n)
    return {"validated": n, "quarantined": 0}
