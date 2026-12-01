"""Module: Python & PySpark Fundamentals (first module of the course).
Centerpiece: deploying pure-Python code as a wheel in Databricks vs running PySpark.
Worked example: credit-card account features (90-day spend, transaction count, decline rate) for a churn model.
Source: General (course-authored).  Each topic = (title, summary, points, "GENERAL-PYSPARK", extra_html)."""
from module_dbx_snowflake import code, diagram, note, table, checklist

SRC = "GENERAL-PYSPARK"
T = []

# 1 ---------------------------------------------------------------------------
T.append(("Python Essentials for AI Engineering",
 "Python is the language of almost every AI tool in this course. This topic covers the parts an Enterprise IT professional needs before writing production AI code: environments, project layout, type hints, data classes and tests.",
 ["Virtual environments and dependency management (venv, pip, uv)", "Project layout: src/ package, pyproject.toml, tests/", "Type hints, dataclasses and Pydantic models", "Logging, exceptions and pytest"],
 SRC,
 diagram(r"""
 card-features/                     one repo = one installable package
 ├── pyproject.toml                 name, version, dependencies, entry points
 ├── src/
 │   └── card_features/
 │       ├── __init__.py
 │       ├── logic.py               pure-Python business logic (pandas)
 │       ├── pandas_job.py          entry point A: single-node job
 │       └── spark_job.py           entry point B: distributed PySpark job
 ├── tests/
 │   ├── test_logic.py              fast unit tests, no Spark needed
 │   └── test_spark_job.py          local SparkSession tests
 └── databricks.yml                 Databricks Asset Bundle: jobs, clusters, targets""")
 + code("python", "src/card_features/models.py", r'''
from dataclasses import dataclass
from datetime import date
from pydantic import BaseModel, Field

@dataclass(frozen=True)
class RunConfig:                      # plain dataclass: internal settings
    run_date: date
    lookback_days: int = 90

class AccountFeatures(BaseModel):     # Pydantic: validated data crossing a boundary
    account_id: str
    spend_90d: float = Field(ge=0)
    txn_count_90d: int = Field(ge=0)
    avg_ticket_90d: float | None
    days_since_last_txn: int | None
    decline_rate_90d: float = Field(ge=0, le=1)''')
 + table(["Tool", "What it is for"], [
    ["<code>venv</code> / <code>uv</code>", "An isolated environment per project, so versions don't collide; <code>uv</code> is a fast installer and lock-file tool"],
    ["<code>pyproject.toml</code>", "The single place for package name, version, dependencies and entry points"],
    ["Type hints + <code>mypy</code>/<code>pyright</code>", "Catch wrong arguments before runtime; coding agents use them as context too"],
    ["Pydantic", "Validates data at boundaries: API payloads, LLM structured output, config"],
    ["<code>pytest</code>", "Unit tests that run in seconds on a laptop or in CI"],
 ])))

# 2 ---------------------------------------------------------------------------
T.append(("pandas & NumPy: Single-Machine Data Work",
 "pandas is the standard Python tool for tabular data that fits in one machine's memory. Most AI prototypes, feature scripts and evaluation notebooks start here.",
 ["DataFrames, vectorized operations and group-by", "Dates, missing values and joins", "Why vectorized code beats Python loops", "Knowing the limit: data must fit in RAM"],
 SRC,
 code("python", "src/card_features/logic.py", r'''
import pandas as pd

def account_features(txns: pd.DataFrame, as_of: pd.Timestamp, lookback_days: int = 90) -> pd.DataFrame:
    """Per-account features for the credit-card churn model.
    txns columns: account_id, txn_ts, amount, status ('approved' | 'declined')."""
    recent = txns[txns["txn_ts"] > as_of - pd.Timedelta(days=lookback_days)]
    approved = recent[recent["status"] == "approved"].groupby("account_id")
    out = pd.DataFrame({
        "spend_90d": approved["amount"].sum(),
        "txn_count_90d": approved["amount"].size(),
        "avg_ticket_90d": approved["amount"].mean(),
        "days_since_last_txn": (as_of - approved["txn_ts"].max()).dt.days,
    })
    decline_rate = (recent["status"] == "declined").groupby(recent["account_id"]).mean()
    out = out.reindex(decline_rate.index)            # keep accounts with only declined txns
    out["decline_rate_90d"] = decline_rate
    out[["spend_90d", "txn_count_90d"]] = out[["spend_90d", "txn_count_90d"]].fillna(0)
    out["txn_count_90d"] = out["txn_count_90d"].astype("int64")
    return out.reset_index()''')
 + note("yellow", "<strong>The limit:</strong> pandas loads everything into one process's memory, and most operations use one CPU core. A 90-day transaction file for 200,000 cardholders (about 10 million rows) is fine on a laptop. Two years of transactions for 30 million cardholders (billions of rows) is not. That is where Spark comes in.")))

# 3 ---------------------------------------------------------------------------
T.append(("PySpark Fundamentals: Distributed DataFrames",
 "Apache Spark spreads data and work across many machines. PySpark is its Python API. You write DataFrame code that looks similar to pandas, and Spark turns it into a plan that runs in parallel on the cluster.",
 ["Driver, executors, partitions and tasks", "Lazy evaluation: transformations vs actions", "Reading and writing Delta tables in Unity Catalog", "Reading a query plan with explain()"],
 SRC,
 diagram(r"""
                 your PySpark code runs here, but only builds a PLAN
 ┌─────────────────────────── DRIVER ───────────────────────────┐
 │ spark.read.table(...).where(...).groupBy(...).agg(...)       │
 │   → logical plan → optimizer (Catalyst) → physical plan      │
 │   → split into stages and tasks, one task per partition      │
 └───────┬─────────────────────┬─────────────────────┬──────────┘
         ▼                     ▼                     ▼
 ┌───────────────┐     ┌───────────────┐     ┌───────────────┐
 │  EXECUTOR 1   │     │  EXECUTOR 2   │     │  EXECUTOR 3   │
 │ partitions    │     │ partitions    │     │ partitions    │
 │ 1, 4, 7 ...   │     │ 2, 5, 8 ...   │     │ 3, 6, 9 ...   │
 └───────────────┘     └───────────────┘     └───────────────┘
   the data is read, filtered and aggregated here, in parallel""")
 + code("python", "pyspark_basics.py", r'''
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.getOrCreate()        # already provided as `spark` in Databricks

txns = spark.read.table("fin.cards.transactions") # nothing is read yet (lazy)

daily = (txns                                     # transformations: build the plan
    .where(F.col("txn_ts") >= "2025-10-01")
    .withColumn("txn_date", F.to_date("txn_ts"))
    .groupBy("txn_date", "merchant_category")
    .agg(F.sum("amount").alias("spend"), F.count("*").alias("txns")))

daily.explain()                                   # inspect the plan: filters pushed into the scan
daily.show(10)                                    # action: now Spark actually runs the job
daily.write.mode("overwrite").saveAsTable("fin.cards.daily_spend_by_mcc")   # action''')
 + table(["Concept", "Meaning", "Why it matters"], [
    ["Transformation", "<code>where</code>, <code>select</code>, <code>groupBy</code>, <code>join</code>: returns a new DataFrame, runs nothing", "Spark can optimize the whole chain before running it"],
    ["Action", "<code>show</code>, <code>count</code>, <code>collect</code>, <code>write</code>: triggers execution", "Each action runs a job; avoid repeating them unnecessarily"],
    ["Partition", "A slice of the data processed by one task", "Parallelism; too few = idle cores, too many = overhead"],
    ["Shuffle", "Moving rows between executors (for <code>groupBy</code>, <code>join</code>)", "Usually the most expensive step of a job"],
    ["<code>collect()</code> / <code>toPandas()</code>", "Brings all rows to the driver", "Safe for small results only; on big data it crashes the driver"],
 ])))

# 4 ---------------------------------------------------------------------------
T.append(("PySpark in Practice: Joins, Windows, Spark SQL & Delta",
 "The everyday PySpark toolkit for AI data preparation: joins, window functions for time-based features, Spark SQL for analysts, and Delta Lake MERGE for incremental updates.",
 ["Joins and broadcast joins", "Window functions for per-account history features", "Spark SQL and DataFrames side by side", "Delta Lake: MERGE, time travel, schema enforcement"],
 SRC,
 code("python", "card_history_features.py", r'''
from pyspark.sql import Window, functions as F

txns = spark.read.table("fin.cards.transactions")
mcc = spark.read.table("fin.ref.merchant_categories")          # small lookup table

w = (Window.partitionBy("account_id").orderBy(F.col("txn_ts").cast("long"))
           .rangeBetween(-30 * 86400, 0))                       # trailing 30 days

enriched = (txns
    .join(F.broadcast(mcc), "merchant_category")                # broadcast: no shuffle of txns
    .withColumn("spend_30d", F.sum("amount").over(w))
    .withColumn("is_travel", (F.col("mcc_group") == "travel").cast("int")))

enriched.createOrReplaceTempView("enriched")
travel_share = spark.sql("""
    SELECT account_id, AVG(is_travel) AS travel_share
    FROM enriched GROUP BY account_id""")

# incremental upsert into a Delta table
travel_share.createOrReplaceTempView("updates")
spark.sql("""
    MERGE INTO fin.cards.account_profile AS t
    USING updates AS s ON t.account_id = s.account_id
    WHEN MATCHED THEN UPDATE SET t.travel_share = s.travel_share
    WHEN NOT MATCHED THEN INSERT (account_id, travel_share) VALUES (s.account_id, s.travel_share)""")''')
 + note("blue", "<strong>Delta Lake</strong> is the table format under Databricks tables. It adds ACID transactions, <code>MERGE</code>, schema enforcement and time travel (<code>VERSION AS OF</code>) on top of Parquet files. Later modules use it for feature tables, inference tables and evaluation results.")))

# 5 ---------------------------------------------------------------------------
T.append(("Bridging Python and Spark: UDFs, pandas UDFs & applyInPandas",
 "Sometimes the logic you need exists only as Python code: a pandas function, a scikit-learn model, an API client. Spark can run that Python on the executors, in parallel. Choosing the right bridge decides whether the job takes minutes or hours.",
 ["Built-in functions first", "Row-at-a-time Python UDFs and why they are slow", "Vectorized pandas UDFs (Apache Arrow)", "applyInPandas: run an existing pandas function per group"],
 SRC,
 code("python", "reuse_pandas_logic_in_spark.py", r'''
import pandas as pd
from pyspark.sql import functions as F
from card_features.logic import account_features      # the SAME pure-Python function from the wheel

AS_OF = pd.Timestamp("2025-12-31")
SCHEMA = ("account_id string, spend_90d double, txn_count_90d long, avg_ticket_90d double, "
          "days_since_last_txn double, decline_rate_90d double")

def per_account(pdf: pd.DataFrame) -> pd.DataFrame:    # runs on executors, one account group at a time
    return account_features(pdf, AS_OF)

feats = (spark.read.table("fin.cards.transactions")
         .select("account_id", "txn_ts", "amount", "status")
         .groupBy("account_id")
         .applyInPandas(per_account, schema=SCHEMA))

# vectorized pandas UDF: a whole column batch at a time
@F.pandas_udf("double")
def risk_band(spend: pd.Series) -> pd.Series:
    return pd.cut(spend, [-1, 500, 5_000, float("inf")], labels=[0.0, 1.0, 2.0]).astype("double")

feats = feats.withColumn("spend_band", risk_band("spend_90d"))''')
 + table(["Option", "How it runs", "Relative speed", "Use when"], [
    ["Built-in functions (<code>F.sum</code>, <code>F.when</code>...)", "Inside the JVM, optimized", "Fastest", "Always, if the logic can be expressed this way"],
    ["pandas UDF / <code>applyInPandas</code> / <code>mapInPandas</code>", "Python on executors, batches via Apache Arrow", "Fast", "Reusing pandas/NumPy/scikit-learn code, model scoring, LLM calls per partition"],
    ["Python UDF (<code>@F.udf</code>)", "Python on executors, one row at a time", "Slow", "Rarely; small data or logic that cannot be vectorized"],
 ])))

# 6 ---------------------------------------------------------------------------
T.append(("Packaging Python Code as a Wheel",
 "A wheel (<code>.whl</code>) is Python's standard built package: your code plus metadata, installable with pip anywhere. In production, Databricks jobs should run versioned wheels, not copied notebook cells.",
 ["pyproject.toml: metadata, dependencies, entry points", "Building the wheel (python -m build or uv build)", "Versioning and where wheels live (Unity Catalog volume, artifact feed)", "Dependency rule: never bundle pyspark"],
 SRC,
 code("toml", "pyproject.toml", r'''
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "card-features"
version = "1.4.0"
requires-python = ">=3.10"
dependencies = [
    "pandas>=2.0",
    "pyarrow>=14",
    "pydantic>=2",
]

[project.optional-dependencies]
dev = ["pytest", "pyspark==3.5.*", "mypy"]   # pyspark for local tests only, never at runtime

[project.scripts]                            # entry points that a Databricks wheel task can call
score_pandas = "card_features.pandas_job:main"
score_spark  = "card_features.spark_job:main"

[tool.setuptools.packages.find]
where = ["src"]''')
 + code("bash", "build.sh", r'''
pip install build
python -m build --wheel          # -> dist/card_features-1.4.0-py3-none-any.whl
pip install -e ".[dev]"          # local development install
pytest -q''')
 + note("yellow", "<strong>Dependency rule:</strong> the Databricks Runtime already includes Spark, pandas, NumPy and pyarrow. Do not list <code>pyspark</code> as a runtime dependency; installing a second copy over the cluster's one breaks the cluster's Spark. Keep it in a <code>dev</code> extra for local tests. Pin other dependencies to versions compatible with your Databricks Runtime release.")))

# 7 ---------------------------------------------------------------------------
T.append(("Wheel vs PySpark: Two Ways to Run the Same Logic on Databricks",
 "The heart of this module. The same credit-card feature logic runs on Databricks in two ways: as a pure-Python wheel that runs on one machine, or as a PySpark job that runs across the cluster. A wheel is how you package code; PySpark is how you distribute the work. Production jobs usually use both.",
 ["Option A: pure-Python wheel on a single-node job cluster", "Option B: PySpark job, also packaged as a wheel", "Where the code actually runs, and what that costs", "Decision guide and common anti-patterns"],
 SRC,
 diagram(r"""
 OPTION A — pure-Python wheel               OPTION B — PySpark code (packaged in the same wheel)
 ┌──────── single-node cluster ────────┐    ┌──────────────── multi-node cluster ───────────────┐
 │ DRIVER (the only machine)           │    │ DRIVER: card_features.spark_job:main              │
 │  card_features.pandas_job:main      │    │   builds the plan, schedules tasks                │
 │  pandas reads ALL rows into RAM     │    └──────┬──────────────────┬──────────────────┬──────┘
 │  computes features on 1 machine     │           ▼                  ▼                  ▼
 │  writes Parquet / table             │    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
 │ no executors doing work             │    │ EXECUTOR 1  │    │ EXECUTOR 2  │    │ EXECUTOR N  │
 └─────────────────────────────────────┘    │ partitions  │    │ partitions  │    │ partitions  │
   limit: one machine's memory and cores    └─────────────┘    └─────────────┘    └─────────────┘
                                              limit: add workers; scales to billions of rows""")
 + code("python", "src/card_features/pandas_job.py — Option A", r'''
import argparse
import pandas as pd
from card_features.logic import account_features

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-date", required=True)
    args = p.parse_args()

    as_of = pd.Timestamp(args.run_date)
    # plain Python I/O: Unity Catalog volumes are mounted as ordinary file paths
    txns = pd.read_parquet("/Volumes/fin/cards/raw/transactions_90d/")
    feats = account_features(txns, as_of)
    feats.to_parquet(f"/Volumes/fin/cards/features/account_features_{args.run_date}.parquet",
                     index=False)
    print(f"{len(feats):,} accounts written")''')
 + code("python", "src/card_features/spark_job.py — Option B", r'''
import argparse
from pyspark.sql import DataFrame, SparkSession, functions as F

def account_features_spark(txns: DataFrame, as_of: str, lookback_days: int = 90) -> DataFrame:
    d = F.lit(as_of).cast("date")
    ok = F.col("status") == "approved"
    recent = txns.where(F.col("txn_ts") > F.date_sub(d, lookback_days))
    return recent.groupBy("account_id").agg(
        F.coalesce(F.sum(F.when(ok, F.col("amount"))), F.lit(0.0)).alias("spend_90d"),
        F.count(F.when(ok, 1)).alias("txn_count_90d"),
        F.avg(F.when(ok, F.col("amount"))).alias("avg_ticket_90d"),
        F.datediff(d, F.max(F.when(ok, F.col("txn_ts")))).alias("days_since_last_txn"),
        F.avg((F.col("status") == "declined").cast("double")).alias("decline_rate_90d"),
    )

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-date", required=True)
    args = p.parse_args()

    spark = SparkSession.builder.getOrCreate()
    feats = (account_features_spark(spark.read.table("fin.cards.transactions"), args.run_date)
             .withColumn("as_of_date", F.lit(args.run_date).cast("date")))
    (feats.write.mode("overwrite")
          .option("replaceWhere", f"as_of_date = '{args.run_date}'")   # idempotent re-runs
          .saveAsTable("fin.cards.account_features"))''')
 + code("yaml", "databricks.yml — both options in one Asset Bundle", r'''
bundle:
  name: card-features

artifacts:
  default:
    type: whl
    build: python -m build --wheel
    path: .

resources:
  jobs:
    card_features_daily:
      name: card-features-daily-${bundle.target}
      job_clusters:
        - job_cluster_key: single_node            # Option A: one VM, no workers
          new_cluster:
            spark_version: 15.4.x-scala2.12
            node_type_id: Standard_E8ds_v5
            num_workers: 0
            spark_conf:
              spark.databricks.cluster.profile: singleNode
              spark.master: "local[*]"
            custom_tags:
              ResourceClass: SingleNode
        - job_cluster_key: spark_cluster          # Option B: driver + autoscaling workers
          new_cluster:
            spark_version: 15.4.x-scala2.12
            node_type_id: Standard_D8ds_v5
            autoscale: {min_workers: 2, max_workers: 10}
      tasks:
        - task_key: features_pandas
          job_cluster_key: single_node
          python_wheel_task:
            package_name: card_features
            entry_point: score_pandas
            parameters: ["--run-date", "{{job.start_time.iso_date}}"]
          libraries:
            - whl: ./dist/*.whl
        - task_key: features_spark
          job_cluster_key: spark_cluster
          python_wheel_task:
            package_name: card_features
            entry_point: score_spark
            parameters: ["--run-date", "{{job.start_time.iso_date}}"]
          libraries:
            - whl: ./dist/*.whl

targets:
  dev:  {mode: development, default: true}
  prod: {mode: production}''')
 + table(["", "Option A — pure-Python wheel", "Option B — PySpark (in a wheel)"], [
    ["Where the logic runs", "Driver only, one machine", "Executors across the cluster; the driver only plans"],
    ["Data size", "Must fit in one machine's memory (roughly up to tens of GB)", "Terabytes; add workers to scale"],
    ["Cluster to use", "Single-node job cluster or serverless", "Multi-node job cluster (autoscaling) or serverless"],
    ["Libraries", "Any Python library: pandas, scikit-learn, requests, LLM SDKs", "Spark API; Python libraries via pandas UDFs"],
    ["Testing", "Plain pytest in seconds, no Spark", "Needs a local SparkSession or Databricks Connect"],
    ["Portability", "Same wheel runs on a laptop, AKS, a function app", "Needs a Spark runtime"],
    ["Startup and cost", "One small VM", "Driver + workers; cheaper per row at scale"],
    ["Typical uses", "API clients, LLM orchestration, small reference data, model scoring of small batches, utilities", "ETL over large tables, features over all transactions, big joins, batch scoring at scale"],
 ])
 + note("purple", "<strong>Parity test result:</strong> on a sample, the two options disagreed for cardholders whose only transactions in 90 days were <em>declined</em>. The first pandas version dropped them; Spark kept them with zero spend. That is exactly the cardholder the churn model cares about. The fix (the <code>reindex</code> in <code>logic.py</code>) came from a test comparing both outputs, which is why Topic 8 makes that test part of CI.")
 + checklist([
    "<strong>Anti-pattern:</strong> pure-Python code on a 10-node cluster. Only the driver works; you pay for 10 idle workers.",
    "<strong>Anti-pattern:</strong> <code>spark.read.table(...).toPandas()</code> on a large table. All rows go to the driver, which runs out of memory.",
    "<strong>Anti-pattern:</strong> Python <code>for</code> loops over rows, or <code>collect()</code> followed by processing. Use built-in functions or pandas UDFs.",
    "<strong>Anti-pattern:</strong> production logic living only in notebooks. Package it in a wheel, version it, test it, deploy it with a bundle.",
    "<strong>Good default:</strong> one wheel, pure-Python logic in plain modules, PySpark wrappers in a separate module, and the job type chosen by data size.",
 ])))

# 8 ---------------------------------------------------------------------------
T.append(("Testing & CI/CD for Python and PySpark Jobs",
 "Test the pure-Python logic with plain pytest, test the PySpark code with a local SparkSession, and add a parity test so both options always agree. Then build the wheel and deploy the bundle from CI to dev, staging and prod.",
 ["Unit tests for pure-Python logic", "PySpark tests with a local SparkSession fixture", "Parity test: pandas and Spark produce the same features", "CI pipeline: test, build wheel, bundle validate, deploy"],
 SRC,
 code("python", "tests/test_spark_job.py", r'''
import pandas as pd
import pytest
from pyspark.sql import SparkSession
from card_features.logic import account_features
from card_features.spark_job import account_features_spark

@pytest.fixture(scope="session")
def spark():
    return SparkSession.builder.master("local[2]").appName("tests").getOrCreate()

TXNS = pd.DataFrame({
    "account_id": ["A", "A", "A", "B"],
    "txn_ts": pd.to_datetime(["2025-12-01", "2025-12-20", "2025-08-01", "2025-12-15"]),
    "amount": [120.0, 80.0, 999.0, 50.0],
    "status": ["approved", "approved", "approved", "declined"],   # B: declined only
})

def test_pandas_and_spark_agree(spark):
    expected = account_features(TXNS, pd.Timestamp("2025-12-31")).set_index("account_id")
    actual = (account_features_spark(spark.createDataFrame(TXNS), "2025-12-31")
              .toPandas().set_index("account_id"))                 # tiny result: toPandas is fine
    assert set(actual.index) == {"A", "B"}
    for col in ["spend_90d", "txn_count_90d", "decline_rate_90d"]:
        pd.testing.assert_series_equal(expected[col].astype(float).sort_index(),
                                       actual[col].astype(float).sort_index(), check_names=False)''')
 + code("yaml", ".github/workflows/deploy.yml", r'''
name: card-features
on: {push: {branches: [main]}}
jobs:
  test-build-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.11"}
      - uses: actions/setup-java@v4                # local Spark needs a JVM
        with: {distribution: temurin, java-version: "17"}
      - run: pip install -e ".[dev]" build && pytest -q
      - uses: databricks/setup-cli@main
      - run: databricks bundle validate -t prod && databricks bundle deploy -t prod
        env:
          DATABRICKS_HOST: ${{ secrets.DATABRICKS_HOST }}
          DATABRICKS_CLIENT_ID: ${{ secrets.DATABRICKS_SP_ID }}
          DATABRICKS_CLIENT_SECRET: ${{ secrets.DATABRICKS_SP_SECRET }}''')
 + note("blue", "<strong>Local development against a real cluster:</strong> Databricks Connect lets the PySpark code in your IDE run on a remote Databricks cluster or serverless compute, so you can debug with real Unity Catalog tables without deploying first. Modules [[M:mlops]] and [[M:dbxsf]] build on this wheel-plus-bundle pattern for ML and RAG models.")))

MODULE = dict(
 id="pyspark",
 title="Python & PySpark Fundamentals",
 level="Beginner", hours=14,
 goal="Build the Python and PySpark foundation the rest of the course relies on, and learn the difference between deploying pure-Python code as a wheel in Databricks and running PySpark: where the code runs, how far it scales, how it is tested and what it costs. The worked example is credit-card account features for a churn model.",
 lab="Create the card-features package with the pandas logic, a PySpark version and a parity test. Build the wheel, deploy both tasks with one Databricks Asset Bundle, and run them on 90 days of synthetic card transactions. Then grow the data 50x and record what happens to each option: run time, memory on the driver and cost.",
 topics=T,
)
