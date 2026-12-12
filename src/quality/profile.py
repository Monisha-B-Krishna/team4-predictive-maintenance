"""Data profiling -> outputs/data_quality_report.json. Owner: Navaneeth.

TODO (Navaneeth): per dataset and sensor: count, nulls, min, max, mean, std,
and a near_constant flag (std close to 0). Recommend `kept_sensors` for config.yaml.
The Data Status page reads this file, so agree its keys with Jerish.
"""


def run(spark, cfg, logger=None) -> dict:
    raise NotImplementedError("profile.py: Navaneeth")
