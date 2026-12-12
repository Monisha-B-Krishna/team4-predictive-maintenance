"""Column names and types for NASA C-MAPSS. Owner: Monisha.

Navaneeth adds SENSOR_RANGES (valid min/max per sensor) from his profiling, via a PR.
The raw .txt files have 26 space-separated columns and no header:
unit number, cycle, 3 operational settings, 21 sensors.
"""
OP_SETTINGS = ["op_setting_1", "op_setting_2", "op_setting_3"]
SENSORS = [f"s{i}" for i in range(1, 22)]
RAW_COLUMNS = ["unit", "cycle"] + OP_SETTINGS + SENSORS  # 26 columns, in file order

# Columns added by ingest.py
KEY_COLUMNS = ["dataset", "unit_id", "cycle", "split"]

DATASETS = ["FD001", "FD002", "FD003", "FD004"]
SPLITS = ["train", "test"]

# TODO (Navaneeth): valid range per sensor, e.g. {"s2": (640.0, 646.0), ...}, from profiling + a margin.
SENSOR_RANGES: dict[str, tuple[float, float]] = {}
