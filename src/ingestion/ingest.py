"""Ingest NASA C-MAPSS text files into one typed Parquet table. Owner: Monisha.

Input  (per dataset FD00x): train_FD00x.txt, test_FD00x.txt, RUL_FD00x.txt
Output: data/raw/readings.parquet  (contract C1 columns, partitioned by dataset)
        data/raw/test_rul.parquet  (true RUL at the last test cycle, one row per test engine)

Run on its own:  python -m src.ingestion.ingest --sample
"""
import argparse
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType

from src.common.config import load_config
from src.common.logger import get_logger
from src.common.schema import RAW_COLUMNS


def parse_cmapss_text(spark: SparkSession, path: str | Path, dataset: str, split: str) -> DataFrame:
    """Read one C-MAPSS .txt file into a typed DataFrame with dataset, unit_id and split added.

    The files are space-separated with trailing spaces, so we read each line as text,
    trim it and split on runs of whitespace. A line with the wrong number of fields
    is kept with nulls so validation (not ingestion) decides what to do with it.
    """
    lines = spark.read.text(str(path))
    parts = F.split(F.trim(F.col("value")), r"\s+")
    cols = []
    for i, name in enumerate(RAW_COLUMNS):
        dtype = IntegerType() if name in ("unit", "cycle") else DoubleType()
        cols.append(parts.getItem(i).cast(dtype).alias(name))
    df = (
        lines.filter(F.length(F.trim(F.col("value"))) > 0)  # skip blank lines
        .select(F.size(parts).alias("n_fields"), *cols)
        .withColumn("dataset", F.lit(dataset))
        .withColumn("split", F.lit(split))
        # unit numbers restart at 1 in every file, so prefix with the dataset (and split for test)
        .withColumn(
            "unit_id",
            F.concat_ws("_", F.lit(dataset), F.lit(split), F.col("unit").cast("string")),
        )
    )
    return df.select("dataset", "unit_id", "unit", "cycle", "split", "n_fields", *RAW_COLUMNS[2:])


def parse_test_rul(spark: SparkSession, path: str | Path, dataset: str) -> DataFrame:
    """RUL_FD00x.txt has one number per line: line i = true RUL after the last cycle of test unit i."""
    values = [float(x) for x in Path(path).read_text().split()]
    rows = [(dataset, f"{dataset}_test_{i}", int(v)) for i, v in enumerate(values, start=1)]
    return spark.createDataFrame(rows, ["dataset", "unit_id", "rul_at_last_cycle"])


def run(spark: SparkSession, cfg: dict, sample: bool = False, logger=None) -> dict:
    logger = logger or get_logger()
    in_dir = cfg["paths"]["sample_input"] if sample else cfg["paths"]["raw_input"]
    frames, rul_frames = [], []
    for ds in cfg["datasets"]:
        for split in ("train", "test"):
            f = Path(in_dir) / f"{split}_{ds}.txt"
            if not f.exists():
                if split == "train" and not sample:
                    raise FileNotFoundError(f"Missing {f}. Run scripts/download_data.py first (or use --sample).")
                logger.warning("ingest: no %s in %s, skipping %s %s", f.name, in_dir, ds, split)
                continue
            frames.append(parse_cmapss_text(spark, f, ds, split))
        rul_file = Path(in_dir) / f"RUL_{ds}.txt"
        if rul_file.exists():
            rul_frames.append(parse_test_rul(spark, rul_file, ds))

    if not frames:
        raise FileNotFoundError(f"No C-MAPSS files found in {in_dir}")
    df = frames[0]
    for other in frames[1:]:
        df = df.unionByName(other)

    out = cfg["paths"]["raw"]
    df.write.mode("overwrite").partitionBy("dataset").parquet(str(out))
    n = spark.read.parquet(str(out)).count()
    logger.info("ingest: wrote %d rows from %s to %s", n, in_dir, out)

    if rul_frames:
        rul = rul_frames[0]
        for other in rul_frames[1:]:
            rul = rul.unionByName(other)
        rul.write.mode("overwrite").parquet(str(cfg["paths"]["test_rul"]))
        logger.info("ingest: wrote %d test RUL rows", rul.count())
    return {"rows": n}


if __name__ == "__main__":
    from src.common.spark_session import get_spark

    p = argparse.ArgumentParser()
    p.add_argument("--sample", action="store_true", help="read from data/sample instead of data/raw")
    a = p.parse_args()
    cfg = load_config()
    run(get_spark(cfg=cfg), cfg, sample=a.sample, logger=get_logger(log_file=cfg["paths"]["log"]))
