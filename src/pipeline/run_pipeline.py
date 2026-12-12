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
from src.models import evaluate, predict, train
from src.quality import profile, validate

ALL_STEPS = ["ingest", "validate", "profile", "features", "train", "evaluate", "predict"]
DEFAULT_STEPS = ALL_STEPS


def _run_of(module):
    """A module's run() function, or a stand-in that says the step is not written yet."""
    if hasattr(module, "run"):
        return module.run

    def missing(*_a, **_k):
        raise NotImplementedError(f"{module.__name__}.run() does not exist yet")

    return missing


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
        "ingest": lambda: _run_of(ingest)(spark, cfg, sample=args.sample, logger=log),
        "validate": lambda: _run_of(validate)(spark, cfg, logger=log),
        "profile": lambda: _run_of(profile)(spark, cfg, logger=log),
        "features": lambda: _run_of(build_features)(spark, cfg, logger=log),
        "train": lambda: _run_of(train)(spark, cfg, logger=log),
        "evaluate": lambda: _run_of(evaluate)(spark, cfg, logger=log),
        "predict": lambda: _run_of(predict)(spark, cfg, logger=log),
    }
    log.info("pipeline: start, steps=%s, sample=%s", steps, args.sample)
    for step in steps:
        t0 = time.time()
        try:
            result = runners[step]()
        except NotImplementedError as e:  # a teammate's step not written yet: skip it, don't break the run
            log.warning("pipeline: step '%s' SKIPPED (not implemented yet: %s)", step, e)
            continue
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
