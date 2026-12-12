"""Check that this laptop can run the project. Everyone runs this once after `pip install -r requirements.txt`.

    python scripts/check_setup.py
"""
import importlib
import shutil
import subprocess
import sys
import tempfile

ok = True


def check(label, cond, hint=""):
    global ok
    print(f"[{'OK ' if cond else 'FAIL'}] {label}" + ("" if cond else f"  -> {hint}"))
    ok = ok and cond


check("Python 3.10 or 3.11", sys.version_info[:2] in [(3, 10), (3, 11)],
      f"you have {sys.version.split()[0]}; PySpark 3.5 is safest on 3.10/3.11")

java = shutil.which("java")
java_ver = ""
if java:
    out = subprocess.run(["java", "-version"], capture_output=True, text=True)
    java_ver = (out.stderr or out.stdout).splitlines()[0] if (out.stderr or out.stdout) else ""
check(f"Java installed {java_ver}", java is not None, "install Java 17 (Temurin) and reopen the terminal")

for pkg in ["pyspark", "pandas", "pyarrow", "sklearn", "plotly", "streamlit", "yaml", "pytest"]:
    try:
        importlib.import_module(pkg)
        check(f"import {pkg}", True)
    except Exception as e:  # noqa: BLE001
        check(f"import {pkg}", False, f"{e}; run pip install -r requirements.txt inside .venv")

if ok:
    try:
        from pyspark.sql import SparkSession

        spark = SparkSession.builder.master("local[1]").appName("check").getOrCreate()
        spark.sparkContext.setLogLevel("ERROR")
        with tempfile.TemporaryDirectory() as d:
            spark.range(5).write.mode("overwrite").parquet(f"{d}/t.parquet")
            n = spark.read.parquet(f"{d}/t.parquet").count()
        spark.stop()
        check("Spark can write and read Parquet", n == 5)
    except Exception as e:  # noqa: BLE001
        check("Spark can write and read Parquet", False,
              f"{type(e).__name__}: {e}. On Windows check winutils.exe and HADOOP_HOME")

print("\nALL GOOD" if ok else "\nSOMETHING FAILED: post the FAIL lines in the group")
sys.exit(0 if ok else 1)
