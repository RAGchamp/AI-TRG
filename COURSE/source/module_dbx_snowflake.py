"""Module: Operationalizing AI/ML on Databricks with Snowflake data (batch + online RAG/GPT use cases).
Worked example: credit-card fraud analytics (financial services).
Source: General (course-authored reference architecture, not from a book).
Each topic = (title, summary, points, "GENERAL", extra_html)."""
import html

def esc(s): return html.escape(s, quote=False)

def code(lang, filename, src):
    return (f'<div class="code-window"><div class="code-titlebar"><span class="dot dot-red"></span>'
            f'<span class="dot dot-yellow"></span><span class="dot dot-green"></span>'
            f'<span class="code-filename">{esc(filename)}</span></div>'
            f'<pre><code class="language-{lang}">{esc(src.strip(chr(10)))}</code></pre></div>')

def diagram(src): return f'<pre class="diagram-pre">{esc(src.strip(chr(10)))}</pre>'

def note(kind, text): return f'<div class="card accent-{kind} shadow-sm mb-3"><div class="card-body py-2"><p class="mb-0 small">{text}</p></div></div>'

def table(head, rows):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="table-responsive"><table class="table table-bordered table-striped lib-table bg-white mb-3"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'

def checklist(items): return '<ul class="checklist">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"

# ------------------------------------------------------------------ CONTENT
T = []

# 0a --------------------------------------------------------------------------
T.append(("Databricks Compute: Cluster Types & Choosing the Right One",
 "Databricks offers several kinds of compute, priced and secured differently. Picking the right one for each workload is the biggest single lever on cost and security. This topic maps every workload in the fraud-alert analyst to its compute.",
 ["All-purpose vs job clusters, single-node vs multi-node", "Serverless compute for notebooks, jobs, SQL and model serving", "Access modes (standard and dedicated) and Unity Catalog", "Runtimes (standard, ML, GPU), Photon, autoscaling, auto-termination, spot", "Cluster policies, instance pools and cost tags"],
 "GENERAL",
 table(["Compute type", "What it is", "Billed / lifetime", "Use it for"], [
    ["<strong>All-purpose cluster</strong>", "A cluster people create and share for interactive work in notebooks", "Higher DBU rate; runs until it auto-terminates", "Exploration and development, never scheduled production jobs"],
    ["<strong>Job cluster</strong>", "Created by a job run, terminated when the run ends", "Lower DBU rate than all-purpose; exists only for the run", "Scheduled production pipelines (classic compute)"],
    ["<strong>Serverless compute</strong> (notebooks, jobs, pipelines)", "Databricks-managed compute that starts in seconds; no VMs to size", "Pay per use; no idle clusters", "Jobs and notebooks when you don't need custom VM types, init scripts or GPUs"],
    ["<strong>SQL warehouse</strong> (serverless, pro, classic)", "Compute tuned for SQL, BI dashboards and Genie", "Per warehouse size; auto-stops", "Analysts querying assessment results, dashboards"],
    ["<strong>Model Serving</strong> (CPU / GPU)", "Serverless REST endpoints for models and AI Gateway", "Per provisioned concurrency; scale-to-zero optional", "The online fraud-alert analyst endpoint"],
    ["<strong>Vector Search endpoint</strong>", "Managed compute that hosts vector indexes", "Per endpoint unit", "The fraud SOP index used by retrieval"],
    ["<strong>Single-node cluster</strong>", "Driver only, no workers (Module [[M:pyspark]], pure-Python wheel)", "Cheapest classic option", "pandas / scikit-learn work that fits in one machine"],
    ["<strong>GPU cluster</strong>", "ML runtime with GPU drivers on GPU VMs", "Most expensive; terminate quickly", "Fine-tuning, large embedding back-fills, deep learning"],
 ])
 + table(["Setting", "Options", "Guidance"], [
    ["Access mode", "<strong>Standard</strong> (formerly shared): many users, isolated from each other. <strong>Dedicated</strong> (formerly single user): one user or one group. <em>No isolation shared</em>: legacy, no Unity Catalog", "Use standard for shared interactive work; dedicated for ML runtimes, GPUs and workloads standard mode does not support. Never use no-isolation clusters with governed data"],
    ["Runtime", "Databricks Runtime (LTS), Runtime for ML (MLflow, scikit-learn, PyTorch pre-installed), GPU variants", "Pin an LTS version in jobs; use the ML runtime for model training"],
    ["Photon", "Vectorized C++ engine for SQL and DataFrame work", "Big speed-ups on joins and aggregations; little benefit for Python UDFs or LLM calls"],
    ["Autoscaling", "Min / max workers", "Good for uneven ETL; for LLM-bound jobs fix the size to control concurrency against rate limits"],
    ["Auto-termination", "Minutes of inactivity", "30&ndash;60 min on all-purpose clusters, enforced by policy"],
    ["Spot instances", "Spare cloud capacity at a discount, may be reclaimed", "Workers of fault-tolerant batch jobs; keep the driver on-demand"],
    ["Instance pools", "Pre-started idle VMs", "Faster job-cluster start-up for frequent short jobs"],
 ])
 + table(["Fraud-alert analyst workload", "Compute", "Why"], [
    ["Data scientists exploring alerts and prompts", "All-purpose cluster (standard access, policy-limited) or serverless notebooks", "Interactive; shared safely under Unity Catalog"],
    ["Nightly batch assessments (Use case A)", "Job cluster with a fixed 4 workers, or serverless jobs", "I/O- and LLM-bound; size fixed so concurrent GPT calls stay under the rate limit"],
    ["Knowledge-index build", "Serverless job", "Short, infrequent run"],
    ["Online &ldquo;Analyze alert&rdquo; requests (Use case B)", "Model Serving endpoint (CPU)", "Always-on REST API with autoscaling, not a cluster"],
    ["Retrieval over fraud SOPs", "Vector Search endpoint", "Managed index serving"],
    ["Fraud-ops dashboards", "Serverless SQL warehouse", "Fast start, auto-stop, BI-friendly"],
    ["Fine-tuning a smaller assessment model (optional)", "GPU job cluster, ML runtime, dedicated access", "GPU needed only for the training run"],
 ])
 + code("json", "cluster-policy-fraud-analytics.json", r'''
{
  "spark_version":           {"type": "unlimited", "defaultValue": "auto:latest-lts"},
  "node_type_id":            {"type": "allowlist", "values": ["Standard_D4ds_v5", "Standard_D8ds_v5"],
                              "defaultValue": "Standard_D4ds_v5"},
  "autoscale.max_workers":   {"type": "range", "maxValue": 8, "defaultValue": 4},
  "autotermination_minutes": {"type": "fixed", "value": 30, "hidden": true},
  "data_security_mode":      {"type": "fixed", "value": "USER_ISOLATION"},
  "custom_tags.cost_center": {"type": "fixed", "value": "fraud-analytics"}
}''')
 + code("yaml", "databricks.yml — the same task on a job cluster or on serverless", r'''
resources:
  jobs:
    fraud_alert_batch:
      name: fraud-alert-batch-${bundle.target}
      tasks:
        - task_key: assess_classic            # classic: you choose VM type and size
          job_cluster_key: batch
          python_wheel_task: {package_name: fraud_ai, entry_point: run_batch}
          libraries: [{whl: ./dist/*.whl}]
        - task_key: assess_serverless         # serverless: no cluster block at all
          environment_key: default
          python_wheel_task: {package_name: fraud_ai, entry_point: run_batch}
      job_clusters:
        - job_cluster_key: batch
          new_cluster:
            spark_version: 15.4.x-scala2.12
            node_type_id: Standard_D4ds_v5
            num_workers: 4                     # fixed: 4 workers x 2 partitions = 8 concurrent GPT calls
            data_security_mode: SINGLE_USER    # dedicated access mode, runs as the job's service principal
            custom_tags: {cost_center: fraud-analytics}
      environments:
        - environment_key: default
          spec:
            client: "1"
            dependencies: [./dist/*.whl]''')
 + note("yellow", "<strong>Most common cost mistake:</strong> scheduling production jobs on an all-purpose cluster. It costs more per DBU, stays up between runs, and mixes people's experiments with production. Run production on job clusters or serverless jobs, and use cluster policies to make the safe choice the default. The <code>cost_center</code> tag lets you report spend per team from <code>system.billing.usage</code> (next topic). The two tasks above are shown as alternatives; a real job keeps one.")
 + note("blue", "<strong>Check before you build:</strong> Databricks renames compute options from time to time (access modes were renamed from shared / single user to standard / dedicated), and serverless features, environment versions and limits differ by cloud and region. Confirm against your workspace.")))

# 0b --------------------------------------------------------------------------
T.append(("Unity Catalog: Governing Data, Models & AI Assets",
 "Unity Catalog is Databricks' single governance layer. Tables, files, ML models, functions and vector indexes all live in one three-level namespace with one permission model, lineage and audit. Everything later in this module (Snowflake data access, the vector index, the registered model, the endpoint) is governed through it.",
 ["Metastore → catalog → schema → object: the three-level namespace", "Managed vs external tables, volumes, external locations and storage credentials", "Privileges and grants for people, groups and service principals", "Row filters and column masks for sensitive card data", "Lineage, audit logs and system tables; environment catalogs; Lakehouse Federation"],
 "GENERAL",
 diagram(r"""
 METASTORE (one per cloud region, attached to the bank's workspaces)
 ├── catalog  ml                          models, features and RAG assets (prod)
 │   └── schema  fraud
 │       ├── table     fraud_kb_chunks            managed Delta table
 │       ├── table     alert_golden_set           evaluation set
 │       ├── table     alert_assessments_mirror   row filter + column mask
 │       ├── index     fraud_kb_chunks_idx        Vector Search index
 │       ├── model     alert_analyst              aliases @champion, @challenger
 │       └── function  mask_card_token, region_filter
 ├── catalog  fraud                       files
 │   ├── schema  landing → volume daily       /Volumes/fraud/landing/daily/
 │   └── schema  rag     → volume fraud_kb    /Volumes/fraud/rag/fraud_kb/
 ├── catalog  ml_dev, ml_stg              same layout per environment, bound to dev / staging workspaces
 └── catalog  snowflake_fraud (foreign)   Lakehouse Federation: read-only view of Snowflake FRAUD_DB""")
 + table(["Object", "What it holds", "Example"], [
    ["Managed table", "Delta table whose files Unity Catalog stores and manages", "<code>ml.fraud.fraud_kb_chunks</code>"],
    ["External table", "Table over files in your own storage path (an <em>external location</em> with a <em>storage credential</em>)", "Raw card-network files kept in an existing data lake"],
    ["Volume", "Governed folder for non-tabular files: PDFs, CSVs, wheels", "<code>/Volumes/fraud/rag/fraud_kb/</code> (fraud SOP documents)"],
    ["Registered model", "MLflow model versions with aliases", "<code>ml.fraud.alert_analyst@champion</code>"],
    ["Function", "SQL / Python UDF; also used for row filters, column masks and agent tools", "<code>ml.fraud.mask_card_token</code>"],
    ["Foreign catalog", "Read-only mirror of an external database through Lakehouse Federation", "<code>snowflake_fraud</code> over Snowflake <code>FRAUD_DB</code>"],
 ])
 + code("sql", "unity_catalog_setup.sql", r'''
-- namespace
CREATE CATALOG IF NOT EXISTS ml;
CREATE SCHEMA  IF NOT EXISTS ml.fraud;
CREATE CATALOG IF NOT EXISTS fraud;
CREATE SCHEMA  IF NOT EXISTS fraud.rag;
CREATE VOLUME  IF NOT EXISTS fraud.rag.fraud_kb;

-- people: fraud analysts read results only
GRANT USE CATALOG ON CATALOG ml                     TO `fraud-analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA ml.fraud         TO `fraud-analysts`;

-- data scientists build in dev, never write to prod directly
GRANT ALL PRIVILEGES ON CATALOG ml_dev              TO `fraud-data-scientists`;

-- the batch job's service principal: least privilege in prod
GRANT USE CATALOG ON CATALOG ml                     TO `sp-fraud-ai-job`;
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA ml.fraud TO `sp-fraud-ai-job`;
GRANT EXECUTE ON MODEL ml.fraud.alert_analyst       TO `sp-fraud-ai-job`;
GRANT USE CATALOG ON CATALOG fraud                  TO `sp-fraud-ai-job`;
GRANT USE SCHEMA ON SCHEMA fraud.landing            TO `sp-fraud-ai-job`;
GRANT READ VOLUME ON VOLUME fraud.landing.daily     TO `sp-fraud-ai-job`;

-- column mask: only investigators see the card token
CREATE OR REPLACE FUNCTION ml.fraud.mask_card_token(card_token STRING)
  RETURN CASE WHEN is_account_group_member('fraud-investigators') THEN card_token
              ELSE '****' END;
ALTER TABLE ml.fraud.alert_assessments_mirror
  ALTER COLUMN card_token SET MASK ml.fraud.mask_card_token;

-- row filter: regional teams see only their region's alerts
CREATE OR REPLACE FUNCTION ml.fraud.region_filter(region STRING)
  RETURN is_account_group_member('fraud-ops-global')
      OR (region = 'US' AND is_account_group_member('fraud-ops-us'))
      OR (region = 'EU' AND is_account_group_member('fraud-ops-eu'));
ALTER TABLE ml.fraud.alert_assessments_mirror
  SET ROW FILTER ml.fraud.region_filter ON (region);''')
 + code("sql", "governance_queries.sql", r'''
-- who accessed the assessment results in the last 7 days? (audit log system table)
SELECT event_time, user_identity.email, action_name, request_params
FROM system.access.audit
WHERE service_name = 'unityCatalog'
  AND request_params['full_name_arg'] = 'ml.fraud.alert_assessments_mirror'
  AND event_date >= current_date() - 7;

-- which tables feed the knowledge-index chunks? (lineage system table)
SELECT DISTINCT source_table_full_name, entity_type
FROM system.access.table_lineage
WHERE target_table_full_name = 'ml.fraud.fraud_kb_chunks';

-- DBUs per day for the fraud team, from the cost_center tag set by the cluster policy
SELECT usage_date, sku_name, SUM(usage_quantity) AS dbus
FROM system.billing.usage
WHERE custom_tags['cost_center'] = 'fraud-analytics'
  AND usage_date >= current_date() - 30
GROUP BY ALL ORDER BY usage_date;''')
 + table(["Governance need (bank)", "Unity Catalog feature"], [
    ["Least privilege for jobs and endpoints", "Grants to service principals; jobs run as a service principal, not a person"],
    ["PCI DSS: limit who sees card identifiers", "Column masks; tokenized values only; no PAN stored in Databricks"],
    ["Regional data access", "Row filters based on group membership"],
    ["Model risk management inventory", "Registered models with versions, aliases and lineage to training data (Module [[M:mlops]])"],
    ["Audit: who accessed what, when", "<code>system.access.audit</code>, retained and queryable"],
    ["Impact analysis before changing a table", "Lineage in Catalog Explorer and <code>system.access.table_lineage</code>"],
    ["Separate dev / staging / prod", "One catalog per environment, bound to the matching workspace"],
    ["Share data with a partner or another platform", "Delta Sharing (open protocol), without copying"],
 ])
 + note("green", "<strong>Design rule:</strong> grant to <em>groups</em> and <em>service principals</em>, never to individual users, and grant at the schema level. Keep production write access for automation only. Then a new analyst is a group-membership change, and an audit question is one SQL query.")
 + note("blue", "<strong>Unity Catalog and compute:</strong> governance is enforced only on compute that supports it: standard or dedicated access mode clusters, serverless, SQL warehouses and Model Serving (previous topic). Column masks and row filters have extra runtime-version requirements on dedicated clusters; check the documentation for your runtime.")))

# 1 ---------------------------------------------------------------------------
T.append(("The Reference Architecture in One Picture",
 "One RAG model, two ways to run it. A nightly batch job and an on-demand endpoint both run the same MLflow model in Databricks. That model reads transaction and cardholder detail from Snowflake, retrieves fraud-operations guidance from a vector index, calls GPT, and writes results back to Snowflake.",
 ["The worked example: an AI fraud-alert analyst for a credit-card issuer", "Where each component lives (Databricks vs Snowflake vs Azure OpenAI)", "What is shared between batch and online, and what differs"],
 "GENERAL",
 note("purple", "<strong>Worked example.</strong> A credit-card issuer's real-time fraud score raises alerts on suspicious transactions. Transactions, cardholder profiles, merchant data and 90-day spending history all live in <strong>Snowflake</strong>. For each alert, an LLM assistant writes a <em>fraud case assessment</em>: a narrative summary, a risk call (likely fraud / likely legitimate / needs review), the fraud typology (card testing, account takeover, card-not-present fraud and so on), the fraud-operations procedures it relies on, and a recommended next action. "
      "It does this <strong>nightly for the day's queued alerts</strong> (batch) and <strong>on demand when a fraud analyst clicks “Analyze alert”</strong> in the case-management console (online). The data stays in Snowflake. Model packaging, retrieval, LLM access, orchestration and serving run in <strong>Databricks</strong>.")
 + diagram(r"""
                         ┌──────────────────────────── SNOWFLAKE ────────────────────────────┐
                         │  FRAUD_DB.CORE.FRAUD_ALERTS      FRAUD_DB.CORE.CARD_TRANSACTIONS  │
                         │  FRAUD_DB.CORE.CARDHOLDERS       FRAUD_DB.CORE.MERCHANTS          │
                         │  FRAUD_DB.CORE.CARD_SPEND_PROFILE                                 │
                         │  FRAUD_DB.AI.ALERT_ASSESSMENTS  ◄─────────────────────────────────┼──── final output
                         └──────────▲─────────────────────────────▲──────────────────────────┘
                                    │ (2) fetch details            │ (5) MERGE results
                                    │  Spark connector (batch)     │
                                    │  Python connector (online)   │
 ┌──────────────────────────────────┴─────────── DATABRICKS ──────┴─────────────────────────────────┐
 │                                                                                                    │
 │   PATH A — BATCH (Lakeflow Job, 01:00)               PATH B — ONLINE (Model Serving endpoint)      │
 │   (1) input: alert IDs file in UC Volume             (1) input: {"alert_id": "A-552190"} via REST  │
 │        │                                                  │                                        │
 │        ▼                                                  ▼                                        │
 │   ┌──────────────────────────────────────────────────────────────────────────────┐                 │
 │   │  ONE MLflow pyfunc model  →  UC: ml.fraud.alert_analyst  @champion            │                 │
 │   │    build context ─► (3) retrieve fraud SOPs ─► (4) prompt GPT ─► validate     │                 │
 │   └───────────────────────────────┬──────────────────────────┬───────────────────┘                 │
 │                                   │                          │                                     │
 │            Mosaic AI Vector Search index           AI Gateway endpoint "fraud-gpt"                 │
 │            (fraud SOPs, typologies, network rules) (external model → Azure OpenAI GPT)             │
 └────────────────────────────────────────────────────────────────────────────────────────────────────┘
        ▲                                                        ▲
        │ nightly file drop                                      │ HTTPS + OAuth token
   Real-time fraud scoring                    Case-management console ─► FastAPI (AKS) ─► endpoint
   (alerts queued for review)""")
 + table(["Dimension", "Path A — Batch", "Path B — Online"], [
    ["Trigger", "Schedule or file arrival (Lakeflow Job)", "An analyst clicks “Analyze alert” → REST call"],
    ["Unit of work", "Thousands of queued alerts per run", "One alert per request"],
    ["Snowflake read", "<strong>One</strong> set-based query, pushed down by the Spark connector", "Point lookup by <code>alert_id</code> with the Python connector (pooled connection)"],
    ["LLM concurrency", "Controlled by Spark partitions (for example 8 concurrent calls)", "Controlled by endpoint concurrency and the AI Gateway rate limit"],
    ["Write-back", "Bulk load to a staging table, then <code>MERGE</code>", "Single-row <code>MERGE</code> (or async through the inference table)"],
    ["Latency target", "Finish before the 06:00 shift starts", "p95 &lt; 8 s end-to-end (the GPT call dominates)"],
    ["Model reference", "<code>models:/ml.fraud.alert_analyst@champion</code> resolved at run time", "Pinned version in the endpoint config"],
 ])
 + note("blue", "<strong>Where this sits next to the fraud model:</strong> the <em>real-time fraud score</em> (a gradient-boosted classifier scoring every authorization in milliseconds) stays as it is. This RAG assistant works <strong>after</strong> it, on the alerts it raises. It gives analysts an explained, procedure-backed starting point, so each alert gets worked faster and more consistently.")
 + note("green", "<strong>Design rule:</strong> put retrieval, prompting, the LLM call and output validation in <strong>one versioned pyfunc model</strong>. Batch and online then produce identical assessments, and one MLflow version tells you exactly which prompt, retriever settings and LLM produced a row in Snowflake. Model-risk reviewers need exactly that.")))

# 2 ---------------------------------------------------------------------------
T.append(("Connecting Databricks to Snowflake",
 "How Databricks reads from and writes to Snowflake securely. Use the Spark connector for bulk work, the Python connector for low-latency lookups, and Lakehouse Federation for ad-hoc SQL.",
 ["Spark Snowflake connector with query pushdown (batch)", "Snowflake Python connector (online serving)", "Lakehouse Federation for read-only exploration", "Key-pair auth, secret scopes, service users and roles"],
 "GENERAL",
 table(["Option", "Read", "Write", "Best for", "Notes"], [
    ["Spark Snowflake connector <code>format(\"snowflake\")</code>", "✔ (pushdown)", "✔ (bulk via stage)", "Batch jobs", "Built into Databricks Runtime. Filters and joins are pushed down to the Snowflake warehouse."],
    ["Snowflake Python connector", "✔", "✔", "Model Serving / small lookups", "Add <code>snowflake-connector-python</code> to the model's pip requirements."],
    ["Lakehouse Federation (foreign catalog)", "✔", "✘ (read-only)", "Exploration, governance in UC", "Query Snowflake tables as <code>sf_fraud.core.card_transactions</code> with UC permissions."],
 ])
 + '<div class="mini-head">Step 1 — Snowflake side: a service user with least privilege</div>'
 + code("sql", "snowflake/setup.sql", r"""
CREATE ROLE IF NOT EXISTS DBX_FRAUD_AI_ROLE;
GRANT USAGE ON WAREHOUSE WH_FRAUD_AI TO ROLE DBX_FRAUD_AI_ROLE;            -- XS/S, AUTO_SUSPEND = 60
GRANT USAGE ON DATABASE FRAUD_DB TO ROLE DBX_FRAUD_AI_ROLE;
GRANT USAGE ON SCHEMA FRAUD_DB.CORE TO ROLE DBX_FRAUD_AI_ROLE;
GRANT SELECT ON ALL TABLES IN SCHEMA FRAUD_DB.CORE TO ROLE DBX_FRAUD_AI_ROLE;
GRANT USAGE, CREATE TABLE ON SCHEMA FRAUD_DB.AI TO ROLE DBX_FRAUD_AI_ROLE;   -- output + staging
-- PANs are tokenized upstream; this role never sees clear card numbers (PCI DSS scope reduction)

CREATE USER IF NOT EXISTS SVC_DBX_FRAUD_AI
  TYPE = SERVICE
  DEFAULT_ROLE = DBX_FRAUD_AI_ROLE
  DEFAULT_WAREHOUSE = WH_FRAUD_AI
  RSA_PUBLIC_KEY = 'MIIBIjANBgkq...';       -- key-pair auth, no password
GRANT ROLE DBX_FRAUD_AI_ROLE TO USER SVC_DBX_FRAUD_AI;

CREATE TABLE IF NOT EXISTS FRAUD_DB.AI.ALERT_ASSESSMENTS (
  ALERT_ID STRING, RUN_ID STRING, MODE STRING,             -- 'batch' | 'online'
  SUMMARY STRING, RISK_ASSESSMENT STRING,                  -- likely_fraud | likely_legitimate | needs_review
  FRAUD_TYPOLOGY STRING, RECOMMENDED_ACTION STRING, CONFIDENCE FLOAT, CITED_SECTIONS ARRAY,
  MODEL_VERSION STRING, PROMPT_VERSION STRING, TOKENS_IN INT, TOKENS_OUT INT,
  CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP());""")
 + '<div class="mini-head">Step 2 — Databricks side: secrets and a reusable options helper</div>'
 + code("bash", "terminal", r"""
databricks secrets create-scope fraud-ai
databricks secrets put-secret fraud-ai sf_private_key   --string-value "$(cat rsa_key.p8)"
databricks secrets put-secret fraud-ai sf_user          --string-value "SVC_DBX_FRAUD_AI"
# grant READ on the scope to the job's service principal and the serving endpoint's identity""")
 + code("python", "src/fraud_ai/snowflake_io.py", r"""
import os

SF_ACCOUNT = os.getenv("SF_ACCOUNT", "myorg-cards")           # <org>-<account>
SF_URL = f"{SF_ACCOUNT}.snowflakecomputing.com"

def spark_options(dbutils, database="FRAUD_DB", schema="CORE") -> dict:
    # Options for spark.read/write.format("snowflake") — used by the BATCH path
    return {
        "sfUrl": SF_URL,
        "sfUser": dbutils.secrets.get("fraud-ai", "sf_user"),
        "pem_private_key": dbutils.secrets.get("fraud-ai", "sf_private_key"),
        "sfDatabase": database, "sfSchema": schema,
        "sfWarehouse": "WH_FRAUD_AI", "sfRole": "DBX_FRAUD_AI_ROLE",
    }

def python_connection():
    # Python connector — used by the ONLINE path inside Model Serving (secrets arrive as env vars)
    import snowflake.connector
    from cryptography.hazmat.primitives import serialization
    key = serialization.load_pem_private_key(os.environ["SF_PRIVATE_KEY"].encode(), password=None)
    return snowflake.connector.connect(
        account=SF_ACCOUNT, user=os.environ["SF_USER"],
        private_key=key.private_bytes(serialization.Encoding.DER,
                                      serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()),
        warehouse="WH_FRAUD_AI", role="DBX_FRAUD_AI_ROLE",
        database="FRAUD_DB", schema="CORE",
        client_session_keep_alive=True)""")
 + note("red", "<strong>Gotchas:</strong> (1) Snowflake bills <em>warehouse time</em>. An online endpoint that queries every few seconds keeps the warehouse awake all day, so size it XS and set <code>AUTO_SUSPEND</code> to 60 s, or use a separate warehouse for online traffic. (2) Open the network path both ways: Databricks egress IPs or Private Link go on the Snowflake network policy. (3) Never put the key in notebooks or job parameters. Use secret scopes only.")))

# 3 ---------------------------------------------------------------------------
T.append(("Building the Knowledge Index for RAG",
 "GPT doesn't know the issuer's fraud procedures, typology guides or card-network dispute rules. Chunk those documents, embed them, and serve them from a Mosaic AI Vector Search index, so the model can cite the real procedure.",
 ["Landing fraud-ops SOPs, typology guides and network rules in a UC Volume", "Parsing and chunking along section boundaries", "Delta Sync vector index with managed embeddings", "Metadata filters (card product, region, effective date)"],
 "GENERAL",
 code("python", "src/fraud_ai/build_index.py", r"""
from pyspark.sql import functions as F
from databricks.vector_search.client import VectorSearchClient

# 1. Parse + chunk (ai_parse_document or your own parser) into a Delta table
docs = (spark.read.format("binaryFile").load("/Volumes/fraud/rag/fraud_kb/")
          .selectExpr("path", "ai_parse_document(content) AS parsed"))
chunks = (docs.transform(split_into_sections)         # your fn: ~400-800 tokens, never split a procedure step
              .withColumn("chunk_id", F.sha2(F.concat_ws("|", "path", "section_id"), 256))
              .select("chunk_id", "chunk_text", "doc_type", "product", "region",
                      "section_id", "effective_from", "path"))
(chunks.write.mode("overwrite").option("delta.enableChangeDataFeed", "true")
       .saveAsTable("ml.fraud.fraud_kb_chunks"))

# 2. Delta Sync index: Databricks computes and refreshes embeddings for you
vsc = VectorSearchClient()
vsc.create_delta_sync_index(
    endpoint_name="vs-fraud",
    source_table_name="ml.fraud.fraud_kb_chunks",
    index_name="ml.fraud.fraud_kb_chunks_idx",
    pipeline_type="TRIGGERED",                       # re-sync after each document release
    primary_key="chunk_id",
    embedding_source_column="chunk_text",
    embedding_model_endpoint_name="databricks-gte-large-en")""")
 + table(["Document type (<code>doc_type</code>)", "Example content", "Why the model needs it"], [
    ["<code>sop</code>", "“SOP-4.3 Card-testing pattern: block card, reissue, contact cardholder through a verified channel”", "Recommended actions must follow approved procedure"],
    ["<code>typology</code>", "Card testing, account takeover, CNP fraud, first-party / bust-out fraud, merchant collusion", "Consistent fraud-type labels for reporting"],
    ["<code>network_rule</code>", "Card-network chargeback reason codes and time limits", "Tells the analyst when a chargeback is possible"],
 ])
 + note("blue", "<strong>Why filters matter:</strong> a consumer credit card alert in the US must only retrieve procedures for <code>product='consumer_credit'</code> and <code>region='US'</code> that were in force on the alert date. Commercial-card and EU procedures differ. These values come from the Snowflake cardholder row and are passed as retrieval filters.")
 + note("yellow", "<strong>Alternative:</strong> if the documents already live in Snowflake, <em>Cortex Search</em> can host the index there. The rest of this architecture stays the same. Only the retriever inside the pyfunc changes.")))

# 4 ---------------------------------------------------------------------------
T.append(("The Shared RAG Model — One MLflow pyfunc",
 "The core of the module: a pyfunc that, for each alert, gets Snowflake details (if not supplied), retrieves fraud procedures, builds a versioned prompt, calls GPT through the AI Gateway, validates the JSON output and returns one row per alert.",
 ["Wrapping a RAG chain as an MLflow pyfunc", "Calling GPT through a Databricks AI Gateway (external model) endpoint", "Structured JSON output and schema validation", "Logging, registering in Unity Catalog and aliasing @champion"],
 "GENERAL",
 '<div class="mini-head">Step 1 — Expose GPT through an AI Gateway endpoint (one place for keys, rate limits, logging)</div>'
 + code("json", "serving/fraud-gpt.json", r"""
{
  "name": "fraud-gpt",
  "config": { "served_entities": [{
      "external_model": {
        "name": "gpt-4o", "provider": "openai", "task": "llm/v1/chat",
        "openai_config": {
          "openai_api_type": "azure",
          "openai_api_key": "{{secrets/fraud-ai/aoai_key}}",
          "openai_api_base": "https://my-aoai.openai.azure.com/",
          "openai_deployment_name": "gpt-4o-fraud",
          "openai_api_version": "2024-10-21" } } }] },
  "ai_gateway": {
    "rate_limits": [{ "calls": 600, "key": "endpoint", "renewal_period": "minute" }],
    "usage_tracking_config": { "enabled": true },
    "inference_table_config": { "enabled": true, "catalog_name": "ml", "schema_name": "fraud" },
    "guardrails": { "input": { "pii": { "behavior": "BLOCK" } } }
  }
}""")
 + '<div class="mini-head">Step 2 — The pyfunc</div>'
 + code("python", "src/fraud_ai/analyst.py", r'''
import json, os, time
import mlflow, pandas as pd
from mlflow.deployments import get_deploy_client
from databricks.vector_search.client import VectorSearchClient

PROMPT_VERSION = "v3"
SYSTEM = """You are a senior card-fraud analyst. Use ONLY the procedures provided.
Return JSON: {"summary": str, "risk_assessment": "likely_fraud"|"likely_legitimate"|"needs_review",
"fraud_typology": str, "recommended_action": str, "confidence": 0-1, "cited_sections": [section_id, ...]}.
If the evidence is inconclusive, answer "needs_review". Never invent section IDs."""

DETAIL_SQL = """
SELECT a.alert_id, a.alert_ts, a.rule_triggered, a.realtime_score,
       t.amount, t.currency, t.channel, t.entry_mode, t.mcc, t.merchant_country,
       m.merchant_name, m.merchant_risk_tier,
       ch.product, ch.region, ch.home_country, ch.account_age_days, ch.credit_limit,
       p.avg_txn_amount_90d, p.txn_count_24h, p.declines_24h, p.distinct_countries_30d
FROM FRAUD_DB.CORE.FRAUD_ALERTS a
JOIN FRAUD_DB.CORE.CARD_TRANSACTIONS t  ON t.txn_id = a.txn_id
JOIN FRAUD_DB.CORE.MERCHANTS m          ON m.merchant_id = t.merchant_id
JOIN FRAUD_DB.CORE.CARDHOLDERS ch       ON ch.card_token = t.card_token
LEFT JOIN FRAUD_DB.CORE.CARD_SPEND_PROFILE p ON p.card_token = t.card_token
WHERE a.alert_id = %(alert_id)s"""          # no PAN, name or address selected — only what the model needs

class AlertAnalyst(mlflow.pyfunc.PythonModel):

    def load_context(self, context):
        cfg = context.model_config or {}
        self.llm_endpoint = os.getenv("LLM_ENDPOINT", cfg.get("llm_endpoint", "fraud-gpt"))
        self.k = int(os.getenv("RETRIEVER_K", cfg.get("k", 6)))
        self.llm = get_deploy_client("databricks")
        self.index = VectorSearchClient(disable_notice=True).get_index(
            endpoint_name="vs-fraud", index_name="ml.fraud.fraud_kb_chunks_idx")
        self._sf = None                                   # lazy: batch never opens it

    # -- online path only: point lookup in Snowflake
    def _details(self, alert_id):
        from fraud_ai.snowflake_io import python_connection
        if self._sf is None or self._sf.is_closed():
            self._sf = python_connection()
        cur = self._sf.cursor(); cur.execute(DETAIL_SQL, {"alert_id": alert_id})
        cols = [c[0].lower() for c in cur.description]; row = cur.fetchone()
        if row is None: raise ValueError(f"alert {alert_id} not found in Snowflake")
        return dict(zip(cols, row))

    def _retrieve(self, d):
        hits = self.index.similarity_search(
            query_text=(f"{d['rule_triggered']} {d['channel']} {d['entry_mode']} "
                        f"MCC {d['mcc']} merchant country {d['merchant_country']}"),
            columns=["section_id", "chunk_text"], num_results=self.k,
            filters={"product": d["product"], "region": d["region"]})
        return hits["result"]["data_array"]

    def _assess(self, d):
        sections = self._retrieve(d)
        ctx = "\n\n".join(f"[{s[0]}] {s[1]}" for s in sections)
        user = (f"ALERT:\n{json.dumps({k: str(v) for k, v in d.items()}, indent=1)}\n\n"
                f"PROCEDURES:\n{ctx}")
        for attempt in range(3):                          # retry on 429 / transient errors
            try:
                r = self.llm.predict(endpoint=self.llm_endpoint, inputs={
                    "messages": [{"role": "system", "content": SYSTEM},
                                 {"role": "user", "content": user}],
                    "temperature": 0, "max_tokens": 700,
                    "response_format": {"type": "json_object"}})
                break
            except Exception:
                if attempt == 2: raise
                time.sleep(2 ** attempt)
        out = json.loads(r["choices"][0]["message"]["content"])
        valid = {str(s[0]) for s in sections}             # guard: only cite retrieved sections
        out["cited_sections"] = [s for s in map(str, out.get("cited_sections", [])) if s in valid]
        if out.get("risk_assessment") not in {"likely_fraud", "likely_legitimate", "needs_review"}:
            out["risk_assessment"] = "needs_review"
        out.update(alert_id=d["alert_id"], prompt_version=PROMPT_VERSION,
                   tokens_in=r["usage"]["prompt_tokens"], tokens_out=r["usage"]["completion_tokens"])
        return out

    def predict(self, context, model_input: pd.DataFrame, params=None):
        rows = []
        for rec in model_input.to_dict("records"):
            d = rec if rec.get("rule_triggered") is not None \
                else self._details(rec["alert_id"])       # batch passes details; online passes only the id
            try:
                rows.append(self._assess(d))
            except Exception as e:                        # one bad alert must not fail the batch
                rows.append({"alert_id": d["alert_id"], "risk_assessment": "error",
                             "summary": str(e)[:500], "prompt_version": PROMPT_VERSION})
        return pd.DataFrame(rows)

mlflow.models.set_model(AlertAnalyst())          # required for models-from-code logging''')
 + '<div class="mini-head">Step 3 — Log, register and alias</div>'
 + code("python", "src/fraud_ai/register.py", r"""
import mlflow
from mlflow.models.resources import DatabricksServingEndpoint, DatabricksVectorSearchIndex
mlflow.set_registry_uri("databricks-uc")

with mlflow.start_run(run_name="alert_analyst_v3"):
    info = mlflow.pyfunc.log_model(
        name="model",
        python_model="src/fraud_ai/analyst.py",            # models-from-code
        code_paths=["src/fraud_ai"],
        model_config={"llm_endpoint": "fraud-gpt", "k": 6},
        pip_requirements=["mlflow", "databricks-vectorsearch",
                          "snowflake-connector-python", "cryptography", "pandas"],
        resources=[DatabricksServingEndpoint("fraud-gpt"),           # automatic auth passthrough
                   DatabricksVectorSearchIndex("ml.fraud.fraud_kb_chunks_idx")],
        input_example={"alert_id": ["A-552190"]},
        registered_model_name="ml.fraud.alert_analyst")

mlflow.MlflowClient().set_registered_model_alias(
    "ml.fraud.alert_analyst", "champion", info.registered_model_version)""")
 + note("green", "<strong>Takeaway:</strong> the prompt, retriever settings and LLM endpoint name are all inside the model version. A new prompt means a new version, validated and then promoted with an alias. This is the same champion/challenger flow as Module [[M:mlops]], applied to an LLM app, and it gives model-risk management (SR 11-7 style) a clear inventory entry for each version.")))

# 5 ---------------------------------------------------------------------------
T.append(("Use Case A — Batch: Alert File → Snowflake Details → RAG + GPT → Snowflake Output",
 "A nightly Lakeflow Job reads the queued alert IDs, pulls transaction, merchant, cardholder and spending-profile detail from Snowflake in one pushed-down query, runs the RAG model with controlled LLM concurrency, and MERGEs the assessments into a Snowflake output table. Analysts start their shift with every alert pre-assessed.",
 ["Job design: tasks, parameters, idempotent run_id", "Set-based enrichment from Snowflake (never row-by-row)", "Throttled LLM inference with mapInPandas", "Writing to Snowflake: stage table + MERGE"],
 "GENERAL",
 diagram(r"""
 Lakeflow Job  fraud-ai-batch   (01:00 daily, or file-arrival trigger)
 ┌──────────────┐   ┌──────────────────────────┐   ┌──────────────────────────┐   ┌───────────────────────┐   ┌─────────────┐
 │ 1 read_input │──►│ 2 enrich_from_sf         │──►│ 3 assess (RAG + GPT)     │──►│ 4 write_to_sf         │──►│ 5 quality   │
 │ UC Volume    │   │ ONE pushdown query       │   │ mapInPandas, 8 parallel  │   │ stage → MERGE         │   │ counts,     │
 │ alert IDs    │   │ ALERTS⋈TXN⋈MERCHANT⋈     │   │ LLM calls, retries       │   │ ALERT_ASSESSMENTS     │   │ error rate, │
 └──────────────┘   │ CARDHOLDER⋈SPEND_PROFILE │   └──────────────────────────┘   └───────────────────────┘   │ token spend │
                    └──────────────────────────┘                                                              └─────────────┘""")
 + code("python", "jobs/batch_assess.py", r'''
import pandas as pd, mlflow
from pyspark.sql import functions as F
from fraud_ai.snowflake_io import spark_options

run_date = dbutils.widgets.get("run_date")                    # e.g. 2026-11-30 (job parameter)
run_id   = f"batch-{run_date}"                                # deterministic → safe re-runs
sf = spark_options(dbutils)

# 1. INPUT — alert IDs queued for review, dropped by the real-time fraud platform
ids = (spark.read.option("header", True)
         .csv(f"/Volumes/fraud/landing/daily/alerts_{run_date}.csv")
         .select("alert_id").dropDuplicates())
ids_list = ",".join(f"'{r.alert_id}'" for r in ids.collect())  # few thousand IDs; else stage a temp table

# 2. ENRICH — one set-based query, executed inside Snowflake (pushdown)
raw = (spark.read.format("snowflake").options(**sf).option("query", f"""
    SELECT a.alert_id, a.alert_ts, a.rule_triggered, a.realtime_score,
           t.amount, t.currency, t.channel, t.entry_mode, t.mcc, t.merchant_country,
           m.merchant_name, m.merchant_risk_tier,
           ch.product, ch.region, ch.home_country, ch.account_age_days, ch.credit_limit,
           p.avg_txn_amount_90d, p.txn_count_24h, p.declines_24h, p.distinct_countries_30d
    FROM FRAUD_DB.CORE.FRAUD_ALERTS a
    JOIN FRAUD_DB.CORE.CARD_TRANSACTIONS t  ON t.txn_id = a.txn_id
    JOIN FRAUD_DB.CORE.MERCHANTS m          ON m.merchant_id = t.merchant_id
    JOIN FRAUD_DB.CORE.CARDHOLDERS ch       ON ch.card_token = t.card_token
    LEFT JOIN FRAUD_DB.CORE.CARD_SPEND_PROFILE p ON p.card_token = t.card_token
    WHERE a.alert_id IN ({ids_list})""").load())
details = raw.toDF(*[c.lower() for c in raw.columns])        # Snowflake returns UPPERCASE names

# 3. ASSESS — partitions = max concurrent GPT calls (stay under the gateway rate limit)
MODEL_URI = "models:/ml.fraud.alert_analyst@champion"
model_version = mlflow.MlflowClient().get_model_version_by_alias(
    "ml.fraud.alert_analyst", "champion").version
COLS = ["alert_id", "summary", "risk_assessment", "fraud_typology", "recommended_action",
        "confidence", "cited_sections", "prompt_version", "tokens_in", "tokens_out"]
OUT_SCHEMA = ("alert_id string, summary string, risk_assessment string, fraud_typology string, "
              "recommended_action string, confidence double, cited_sections array<string>, "
              "prompt_version string, tokens_in int, tokens_out int")

def assess(batches):
    model = mlflow.pyfunc.load_model(MODEL_URI)                # once per partition
    for pdf in batches:
        out = model.predict(pdf)
        for c in COLS:                                         # ensure every column exists
            if c not in out: out[c] = None
        yield out[COLS]

results = (details.repartition(8).mapInPandas(assess, OUT_SCHEMA)
           .withColumn("run_id", F.lit(run_id)).withColumn("mode", F.lit("batch"))
           .withColumn("model_version", F.lit(model_version)))
results = results.cache(); results.count()                    # materialize once — LLM calls are expensive

# 4. OUTPUT — bulk load to a stage table, then idempotent MERGE in Snowflake
(results.write.format("snowflake").options(**spark_options(dbutils, schema="AI"))
        .option("dbtable", "ALERT_ASSESSMENTS_STAGE").mode("overwrite").save())

spark._jvm.net.snowflake.spark.snowflake.Utils.runQuery(spark_options(dbutils, schema="AI"), """
MERGE INTO FRAUD_DB.AI.ALERT_ASSESSMENTS t
USING FRAUD_DB.AI.ALERT_ASSESSMENTS_STAGE s
  ON t.ALERT_ID = s.ALERT_ID AND t.RUN_ID = s.RUN_ID
WHEN MATCHED THEN UPDATE SET SUMMARY = s.SUMMARY, RISK_ASSESSMENT = s.RISK_ASSESSMENT,
     FRAUD_TYPOLOGY = s.FRAUD_TYPOLOGY, RECOMMENDED_ACTION = s.RECOMMENDED_ACTION,
     CONFIDENCE = s.CONFIDENCE, CITED_SECTIONS = s.CITED_SECTIONS, MODEL_VERSION = s.MODEL_VERSION
WHEN NOT MATCHED THEN INSERT (ALERT_ID, RUN_ID, MODE, SUMMARY, RISK_ASSESSMENT, FRAUD_TYPOLOGY,
     RECOMMENDED_ACTION, CONFIDENCE, CITED_SECTIONS, MODEL_VERSION, PROMPT_VERSION, TOKENS_IN, TOKENS_OUT)
VALUES (s.ALERT_ID, s.RUN_ID, s.MODE, s.SUMMARY, s.RISK_ASSESSMENT, s.FRAUD_TYPOLOGY,
     s.RECOMMENDED_ACTION, s.CONFIDENCE, s.CITED_SECTIONS, s.MODEL_VERSION, s.PROMPT_VERSION,
     s.TOKENS_IN, s.TOKENS_OUT)""")''')
 + code("yaml", "resources/fraud_ai_batch.job.yml (Databricks Asset Bundle)", r"""
resources:
  jobs:
    fraud_ai_batch:
      name: fraud-ai-batch-${bundle.target}
      schedule: { quartz_cron_expression: "0 0 1 * * ?", timezone_id: "UTC" }
      parameters:
        - { name: run_date, default: "{{job.start_time.iso_date}}" }
      tasks:
        - task_key: assess_and_write
          python_wheel_task: { package_name: fraud_ai, entry_point: batch_assess }
          job_cluster_key: llm_batch
          libraries: [{ whl: ../dist/*.whl }]
          max_retries: 1
      job_clusters:
        - job_cluster_key: llm_batch
          new_cluster:
            spark_version: 16.4.x-scala2.12
            node_type_id: Standard_D4ds_v5
            num_workers: 2                                    # I/O-bound: LLM latency, not CPU
            spark_env_vars: { SF_ACCOUNT: "myorg-cards", LLM_ENDPOINT: "fraud-gpt" }
      email_notifications: { on_failure: [fraud-ml-oncall@example.com] }""")
 + table(["Knob", "Why it matters", "Starting value"], [
    ["Partitions in <code>repartition(n)</code>", "= concurrent GPT calls. Too high → 429s; too low → misses the shift-start SLA", "8 (≈ 600 calls/min gateway limit ÷ ~5 s per call × safety)"],
    ["<code>results.cache()</code> + <code>count()</code>", "Prevents Spark from re-running the LLM step when an action is re-evaluated", "Always"],
    ["Deterministic <code>run_id</code>", "Re-running a failed night overwrites instead of duplicating", "<code>batch-{run_date}</code>"],
    ["Per-row error capture", "One bad alert → <code>risk_assessment='error'</code>, not a failed job", "Alert if error rate &gt; 2 %"],
 ])
 + note("red", "<strong>Anti-pattern:</strong> calling Snowflake once per alert from inside the batch UDF. Thousands of round-trips keep the warehouse busy and get slower every night. Enrich <em>set-based</em> in step 2, and let the pyfunc see that the details are already present.")))

# 6 ---------------------------------------------------------------------------
T.append(("Use Case B — Online: Analyst Request → Endpoint → Snowflake → RAG + GPT → Response + Snowflake",
 "A fraud analyst opens a fresh alert and clicks “Analyze alert”. The console calls a Databricks Model Serving endpoint that serves the same model version. The model looks up the alert in Snowflake, runs retrieval and GPT, returns the assessment within seconds, and records it in Snowflake.",
 ["Serving the pyfunc on a Model Serving endpoint with secrets as env vars", "Request/response contract and latency budget", "Writing the result back to Snowflake: sync vs async", "Calling the endpoint from an application (FastAPI on AKS)"],
 "GENERAL",
 diagram(r"""
 Analyst ─click─► Case-management console ─► FastAPI (AKS) ─POST /serving-endpoints/fraud-alert-analyst/invocations─►
                                                         │  (OAuth M2M token, Private Link)
   ┌──────────────── Databricks Model Serving: fraud-alert-analyst (pinned v12, scale-to-zero off) ──────────┐
   │ (1) receive {"alert_id": "A-552190"}                                                        ~5 ms       │
   │ (2) Snowflake point lookup (pooled Python connection)                                       80–250 ms   │
   │ (3) Vector Search: top-6 procedure sections, filtered by product/region                     50–120 ms   │
   │ (4) GPT via AI Gateway endpoint "fraud-gpt" (JSON mode, 700 max tokens)                     2–6 s       │
   │ (5) validate output → return JSON                                                           ~5 ms       │
   └───────────────────────────────┬─────────────────────────────────────────────────────────────────────────┘
                                   ├──► response to console (analyst sees assessment)
                                   └──► inference table (Delta) ──► sync job every 5 min ──► MERGE into
                                                                   FRAUD_DB.AI.ALERT_ASSESSMENTS (mode='online')""")
 + code("json", "serving/fraud-alert-analyst.json", r"""
{
  "name": "fraud-alert-analyst",
  "config": {
    "served_entities": [{
      "entity_name": "ml.fraud.alert_analyst",
      "entity_version": "12",
      "workload_size": "Small",
      "scale_to_zero_enabled": false,
      "environment_vars": {
        "SF_ACCOUNT": "myorg-cards",
        "SF_USER": "{{secrets/fraud-ai/sf_user}}",
        "SF_PRIVATE_KEY": "{{secrets/fraud-ai/sf_private_key}}",
        "LLM_ENDPOINT": "fraud-gpt",
        "RETRIEVER_K": "6"
      }
    }]
  },
  "ai_gateway": {
    "inference_table_config": { "enabled": true, "catalog_name": "ml", "schema_name": "fraud",
                                "table_name_prefix": "fraud_alert_analyst" }
  }
}""")
 + code("bash", "request / response", r"""
curl -s -X POST "$DATABRICKS_HOST/serving-endpoints/fraud-alert-analyst/invocations" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"dataframe_records": [{"alert_id": "A-552190"}]}'

{"predictions": [{
  "alert_id": "A-552190",
  "summary": "Card-not-present purchase of $2,480 at an electronics merchant in RO, 14 minutes after three $1 authorizations at different merchants. Cardholder is US-based with no foreign CNP activity in 90 days.",
  "risk_assessment": "likely_fraud",
  "fraud_typology": "card_testing_then_cnp",
  "recommended_action": "Block card and reissue; contact cardholder via verified channel; decline pending auths.",
  "confidence": 0.91, "cited_sections": ["SOP-4.3", "TYP-CT-02"],
  "prompt_version": "v3", "tokens_in": 2140, "tokens_out": 174 }]}""")
 + code("python", "api/app/routes/analyze.py (FastAPI on AKS)", r"""
import os, httpx
from fastapi import APIRouter, HTTPException
router = APIRouter()
ENDPOINT = f"{os.environ['DATABRICKS_HOST']}/serving-endpoints/fraud-alert-analyst/invocations"
client = httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=3.0))

@router.post("/v1/fraud/alerts/{alert_id}/analyze")
async def analyze(alert_id: str):
    token = await get_databricks_token()            # OAuth M2M via service principal, cached
    r = await client.post(ENDPOINT, headers={"Authorization": f"Bearer {token}"},
                          json={"dataframe_records": [{"alert_id": alert_id}]})
    if r.status_code == 429: raise HTTPException(503, "Analysis busy, retry shortly")
    r.raise_for_status()
    return r.json()["predictions"][0]""")
 + table(["Write-back option", "How", "Pros", "Cons"], [
    ["<strong>Async (recommended)</strong>", "Endpoint inference table → small scheduled job MERGEs new rows into Snowflake every 5 min", "No extra latency; retries and replays are easy; one writer to Snowflake", "Output appears in Snowflake within minutes, not instantly"],
    ["Sync", "Add a <code>persist=True</code> param; pyfunc runs a single-row <code>MERGE</code> after generating", "Instantly visible in Snowflake (for example to a downstream case-routing rule)", "+100–300 ms per request; a Snowflake outage fails analyst requests; warehouse stays awake"],
 ])
 + note("green", "<strong>Same workflow, different trigger:</strong> online uses the <em>same</em> pyfunc as batch. The only difference is that the record contains just <code>alert_id</code>, so the model fetches details from Snowflake itself. The output columns match batch, so fraud-ops dashboards can't tell (or care) which path wrote a row, except for <code>MODE</code>.")))

# 7 ---------------------------------------------------------------------------
T.append(("Security, Compliance & Data Protection",
 "Card data is among the most regulated data in financial services. Sending it to an LLM needs PCI DSS scope control, least privilege, private networking, data minimization, model-risk governance and a full audit trail.",
 ["Service principals for jobs and endpoints, Snowflake service user with key-pair auth", "PCI DSS: tokenized card numbers only; nothing sensitive in prompts", "Private Link: Databricks ↔ Snowflake ↔ Azure OpenAI", "Model risk management, audit and human decisioning"],
 "GENERAL",
 table(["Layer", "Control", "Where configured"], [
    ["Identity", "Jobs run as a service principal; endpoint permissions are CAN_QUERY for the API's SP only", "Databricks workspace / bundle"],
    ["Snowflake access", "<code>SVC_DBX_FRAUD_AI</code> (TYPE=SERVICE, key-pair), role limited to CORE read + AI write", "Snowflake RBAC"],
    ["Card data (PCI DSS)", "Only <code>card_token</code> is used. No PAN, CVV, expiry, cardholder name or address is selected or sent to GPT", "DETAIL_SQL + upstream tokenization"],
    ["Secrets", "Keys only in secret scope <code>fraud-ai</code>, injected as <code>{{secrets/…}}</code>", "Databricks secrets"],
    ["Network", "Private Link to Snowflake and Azure OpenAI; Snowflake network policy allows only Databricks egress", "Azure / Snowflake"],
    ["PII guardrail", "AI Gateway PII guardrail BLOCKs requests that contain personal data", "AI Gateway"],
    ["LLM data use", "Azure OpenAI deployment with data residency, retention and abuse-monitoring settings approved by compliance", "Azure OpenAI"],
    ["Model risk", "Each model version (prompt, retriever, LLM) is inventoried, validated and approved before <code>@champion</code>", "MRM process + UC registry"],
    ["Audit", "Inference tables + <code>RUN_ID</code>/<code>MODEL_VERSION</code>/<code>PROMPT_VERSION</code> on every output row", "Delta + Snowflake"],
 ])
 + note("red", "<strong>Human in the loop:</strong> the assistant <em>recommends</em>. A fraud analyst decides. Blocking a card, declining a transaction or closing an account must stay an analyst action (or a separately governed rule), never a direct effect of LLM output. Cardholders who are wrongly blocked are a customer-harm and complaints risk.")))

# 8 ---------------------------------------------------------------------------
T.append(("Evaluation, Monitoring & Cost Control",
 "Treat the RAG model like any production model: evaluate before promotion, trace in production, watch quality and spend.",
 ["Offline evaluation with MLflow GenAI evaluation and LLM judges (groundedness, relevance, correctness)", "Validating against analyst-confirmed fraud outcomes", "Production metrics: latency, error rate, needs_review rate, agreement with analysts, tokens", "Cost levers on both platforms"],
 "GENERAL",
 code("python", "src/fraud_ai/evaluate.py", r"""
import mlflow, pandas as pd
from mlflow.genai.scorers import RetrievalGroundedness, RelevanceToQuery, Guidelines

challenger = mlflow.pyfunc.load_model("models:/ml.fraud.alert_analyst@challenger")
eval_set = spark.table("ml.fraud.alert_golden_set").toPandas()   # 200 alerts with confirmed outcomes
results = mlflow.genai.evaluate(
    data=eval_set,
    predict_fn=lambda alert_id: challenger.predict(pd.DataFrame([{"alert_id": alert_id}])).iloc[0].to_dict(),
    scorers=[RetrievalGroundedness(), RelevanceToQuery(),
             Guidelines(name="cites_procedure",
                        guidelines="Every recommended action cites at least one SOP section.")])
# promote challenger → @champion only if groundedness ≥ champion and
# agreement with confirmed fraud outcomes ≥ 0.85 (and false 'likely_legitimate' on confirmed fraud ≤ 2 %)""")
 + table(["Signal", "Source", "Alert when"], [
    ["p95 latency (online)", "Endpoint metrics", "&gt; 8 s for 15 min"],
    ["LLM 429 / error rate", "AI Gateway usage + inference table", "&gt; 2 %"],
    ["Analyst agreement", "ALERT_ASSESSMENTS joined to final case disposition", "Drops below 85 %"],
    ["Missed fraud (assistant said <code>likely_legitimate</code>, case confirmed fraud)", "Case outcomes", "&gt; 2 %, the costliest error"],
    ["<code>needs_review</code> share", "ALERT_ASSESSMENTS", "Shifts by &gt; 10 pts week over week (new fraud pattern or stale SOPs)"],
    ["Tokens per alert / daily spend", "TOKENS_IN/OUT, gateway usage", "&gt; budget"],
    ["Snowflake credits (WH_FRAUD_AI)", "Snowflake ACCOUNT_USAGE", "Warehouse never suspends"],
 ])
 + note("yellow", "<strong>Cost levers:</strong> skip the LLM for alerts the real-time score already marks as near-certain, and spend tokens on the ambiguous middle band. Trim retrieved context (k, chunk size). Use a smaller GPT model for routine typologies. Cache assessments by <code>(alert_id, model_version)</code> so re-clicks don't re-bill. Run batch on a small job cluster, since the work is I/O-bound. Keep the Snowflake warehouse XS with a 60 s auto-suspend.")))

# 9 ---------------------------------------------------------------------------
T.append(("CI/CD, Environments & Go-Live Checklist",
 "Ship the batch job, the endpoint, the vector index and the gateway config together from one Databricks Asset Bundle, promoted dev → staging → prod.",
 ["One bundle: job + serving endpoint + index pipeline + model registration", "Per-environment Snowflake databases and secret scopes", "Promotion gates based on evaluation and model-risk approval", "Go-live checklist"],
 "GENERAL",
 table(["Environment", "Databricks catalog", "Snowflake", "LLM endpoint"], [
    ["dev", "<code>ml_dev.fraud</code>", "<code>FRAUD_DB_DEV</code> (synthetic / masked transactions)", "fraud-gpt-dev (low rate limit)"],
    ["staging", "<code>ml_stg.fraud</code>", "<code>FRAUD_DB_STG</code>", "fraud-gpt-stg"],
    ["prod", "<code>ml.fraud</code>", "<code>FRAUD_DB</code>", "fraud-gpt"],
 ])
 + checklist([
    "Snowflake service user, role, warehouse (auto-suspend) and output table created per environment",
    "Secrets in scope <code>fraud-ai</code>; job SP and endpoint can read them; no keys in code or job params",
    "PCI DSS review: no PAN or sensitive authentication data reaches Databricks prompts or logs",
    "Vector index synced; retrieval filters tested for each card product and region",
    "Golden-set evaluation passed; challenger beats champion; model-risk approval recorded; alias <code>@champion</code> set",
    "Batch: dry run on 1 day of alerts; MERGE idempotency verified by re-running the same <code>run_date</code>",
    "Batch: partitions tuned so 429 rate stays &lt; 1 % and the run finishes before the 06:00 shift",
    "Online: load test at peak analyst concurrency; p95 &lt; 8 s; scale-to-zero disabled during fraud-ops hours",
    "Online: inference-table → Snowflake sync job scheduled and monitored",
    "Dashboards and alerts live (latency, errors, analyst agreement, missed fraud, token spend, Snowflake credits)",
    "Runbook: rollback = move alias / repin endpoint version; disable job; analysts fall back to manual review",
 ])))

MODULE = dict(
 id="dbxsf",
 title="Operationalizing AI/ML on Databricks with Snowflake Data",
 level="Advanced", hours=20,
 goal="Learn the Databricks platform foundations (compute types and Unity Catalog governance), then run a RAG + GPT model in Databricks that gets its data from Snowflake and writes results back to Snowflake, in two ways: a scheduled batch job, and an online endpoint a user triggers on demand. Both run the same versioned model. The worked example is credit-card fraud analytics.",
 lab="Build the fraud-alert analyst end to end. First set up the platform: a cluster policy for the team, the ml and fraud catalogs with grants for an analyst group and the job service principal, and a column mask on card tokens. Then create the Snowflake service user and tables with synthetic card transactions, index 20 fraud SOP and typology documents in Vector Search, and log the pyfunc to Unity Catalog. Run the batch job for one day of alerts and confirm the rows MERGE into ALERT_ASSESSMENTS. Then deploy the endpoint, call it for a single alert from a small FastAPI app, and confirm the same assessment appears in Snowflake with MODE='online'.",
 topics=T,
)
