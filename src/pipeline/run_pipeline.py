"""Run the whole pipeline in order, with logging and clean failure. Owner: Monisha.

Examples:
  python -m src.pipeline.run_pipeline --sample                     # small committed sample
  python -m src.pipeline.run_pipeline                              # full data in data/raw
  python -m src.pipeline.run_pipeline --steps ingest,validate      # only some steps

Re-running is safe: every step overwrites its own output.
"""
import argparse
import sys
import time

from src.common.config import load_config
from src.common.logger import get_logger
from src.common.spark_session import get_spark
from src.features import build_features
from src.ingestion import ingest
from src.models import predict, train
from src.quality import validate

ALL_STEPS = ["ingest", "validate", "features", "train", "predict"]
DEFAULT_STEPS = ["ingest", "validate", "features"]  # add train,predict once core v1 has them


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Team 4 predictive maintenance pipeline")
    ap.add_argument("--sample", action="store_true", help="use data/sample instead of the full data")
    ap.add_argument("--steps", default=",".join(DEFAULT_STEPS), help=f"comma list from {ALL_STEPS}")
    ap.add_argument("--config", default=None, help="path to a config.yaml (default: config/config.yaml)")
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    log = get_logger(log_file=cfg["paths"]["log"])
    steps = [s.strip() for s in args.steps.split(",") if s.strip()]
    unknown = set(steps) - set(ALL_STEPS)
    if unknown:
        log.error("Unknown step(s): %s", unknown)
        return 2

    spark = get_spark(cfg=cfg)
    runners = {
        "ingest": lambda: ingest.run(spark, cfg, sample=args.sample, logger=log),
        "validate": lambda: validate.run(spark, cfg, logger=log),
        "features": lambda: build_features.run(spark, cfg, logger=log),
        "train": lambda: train.run(spark, cfg, logger=log),
        "predict": lambda: predict.run(spark, cfg, logger=log),
    }
    log.info("pipeline: start, steps=%s, sample=%s", steps, args.sample)
    for step in steps:
        t0 = time.time()
        try:
            result = runners[step]()
        except Exception as e:  # stop at the first failure, say where, exit non-zero
            log.exception("pipeline: step '%s' FAILED: %s", step, e)
            spark.stop()
            return 1
        log.info("pipeline: step '%s' done in %.1fs %s", step, time.time() - t0, result)
    log.info("pipeline: finished OK")
    spark.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
