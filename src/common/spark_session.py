"""Build one laptop-friendly SparkSession. Owner: Monisha."""
from pyspark.sql import SparkSession


def get_spark(app_name: str = "team4-predictive-maintenance", cfg: dict | None = None) -> SparkSession:
    spark_cfg = (cfg or {}).get("spark", {})
    spark = (
        SparkSession.builder.appName(app_name)
        .master(spark_cfg.get("master", "local[*]"))
        # Default is 200 shuffle partitions, far too many for a laptop-sized dataset.
        .config("spark.sql.shuffle.partitions", spark_cfg.get("shuffle_partitions", 8))
        .config("spark.driver.memory", spark_cfg.get("driver_memory", "2g"))
        .config("spark.sql.session.timeZone", "UTC")
        # Always save to the local disk, even if the machine has Hadoop/HDFS configured
        .config("spark.hadoop.fs.defaultFS", "file:///")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark
