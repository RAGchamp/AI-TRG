"""Module: RAG Design Patterns - Searching Large Documents for Business-Relevant Content.
Worked example: find and analyze everything about income tax expense in a 400-page bank annual report.
Patterns: FAISS -> hybrid + re-ranking -> Azure AI Search / Foundry IQ -> Elasticsearch -> Google Vertex AI Search.
Source: General (course-authored design patterns, not from a book).
Each topic = (title, summary, points, "GENERAL-RAGDP", extra_html)."""
from module_dbx_snowflake import code, diagram, note, table, checklist

SRC = "GENERAL-RAGDP"
T = []

# 1 ---------------------------------------------------------------------------
T.append(("The Problem: Finding Everything About One Topic in a 400-Page Report",
 "A business user rarely asks one neat question. They ask for everything a long document says about one subject. This topic frames the problem that every pattern in this module solves, using a bank's 400-page annual report and the subject income tax expense.",
 ["The worked example: income tax expense in a 400-page annual report", "Why Ctrl-F and naive top-5 RAG both fall short", "Recall first, then precision: what good retrieval means here", "The solution ladder this module walks through"],
 SRC,
 note("purple", "<strong>Worked example.</strong> The bank's tax reporting team asks IT for help: <em>&ldquo;From our FY2025 annual report, pull together everything about income tax expense: the amount, the effective tax rate and what drove it, deferred taxes, uncertain tax positions and any tax risks we disclosed. Give page references so we can check it.&rdquo;</em> "
      "The report is 400 pages of narrative, tables and footnotes. The same subject appears under many names and in many places, and the most important facts sit in tables.")
 + diagram(r"""
 FY2025 ANNUAL REPORT (400 pages)                   where income-tax content actually lives
 ┌──────────────────────────────────────────────┐
 │ p.1-20     Shareholder letter, highlights    │ ◄── p.6    effective tax rate in a KPI table
 │ p.21-60    Risk factors                      │ ◄── p.38   tax law changes, global minimum tax
 │ p.61-150   Management's discussion (MD&A)    │ ◄── p.92-93 "Income tax expense" + ETR drivers
 │ p.151-160  Financial statements              │ ◄── p.152  income statement line; p.155 taxes paid
 │ p.161-360  Notes to financial statements     │ ◄── p.268-275 Note 18 Income Taxes (6 tables)
 │ p.361-400  Supplementary data, exhibits      │ ◄── p.372  quarterly tax expense
 └──────────────────────────────────────────────┘
   about 15 relevant pages out of 400, spread across 6 sections, using at least 10 different terms""")
 + table(["Approach", "What happens", "Why it falls short"], [
    ["Ctrl-F for <em>income tax</em>", "Finds the exact phrase only", "Misses <em>provision for taxes</em>, <em>effective rate</em>, <em>deferred tax asset</em>, <em>unrecognized tax benefits</em> and <em>Pillar Two</em>"],
    ["Naive RAG (vector top-5)", "Returns the 5 chunks most similar to the question", "Five chunks cannot cover 15 pages. Tables embed poorly, so the reconciliation table is often missed."],
    ["Paste the whole report into an LLM", "Uses a long-context model", "Works for one-off reading, but costs about 250k input tokens per question, is slow, and details in the middle are easy to lose"],
 ])
 + table(["Rung", "Pattern", "Topic"], [
    ["1", "Structure-aware ingestion: pages, sections, tables, metadata", "2"],
    ["2", "FAISS: local vector search baseline", "3"],
    ["3", "Hybrid search (keyword + vector), query expansion, re-ranking", "4"],
    ["4", "Managed: Azure AI Search and Foundry IQ agentic retrieval", "5"],
    ["5", "Managed: Elasticsearch", "6"],
    ["6", "Managed: Google Vertex AI Search", "7"],
    ["7", "Section routing, parent-document retrieval and long context", "8"],
    ["8", "From retrieval to analysis: structured extraction with citations", "9"],
    ["9", "Choosing a pattern and measuring retrieval quality", "10"],
 ])
 + note("green", "<strong>Design rule:</strong> for &ldquo;find everything about X&rdquo; use cases, measure <strong>recall</strong> first: did we find all the relevant pages? An LLM can discard an irrelevant chunk, but it cannot analyze a page that retrieval never returned.")))

# 2 ---------------------------------------------------------------------------
T.append(("Ingesting Long Reports: Parsing, Chunking & Metadata",
 "Retrieval quality is decided at ingestion. Keep page numbers, section headings and tables. Chunk along the document's own structure, and give every chunk a short header that says where it came from.",
 ["PDF parsing options: PyMuPDF, pdfplumber, Azure Document Intelligence, Google layout parser", "Section-aware chunking with overlap", "Tables as Markdown chunks of their own", "Contextual headers and metadata (page, section, note number, kind, fiscal year)"],
 SRC,
 code("python", "ingest_annual_report.py", r'''
import re
import fitz  # PyMuPDF

# headings in an annual report: "Note 18. Income Taxes", "Item 7. Management's Discussion...", ALL-CAPS titles
HEADING = re.compile(r"^(Note\s+\d+[.:]?\s+.+|Item\s+\d+[A-Z]?\.\s+.+|[A-Z][A-Z &,\-]{6,})$")

def load_pages(path):
    doc = fitz.open(path)
    for pno, page in enumerate(doc, start=1):
        tables = [t.to_markdown() for t in page.find_tables().tables]
        yield pno, page.get_text("text"), tables

def chunk_report(path, fiscal_year, max_chars=2000, overlap=200):
    chunks, section = [], "Front matter"
    for pno, text, tables in load_pages(path):
        buf = ""
        for line in text.splitlines():
            if HEADING.match(line.strip()):
                if buf.strip():
                    chunks.append(dict(text=buf, page=pno, section=section, kind="text"))
                section, buf = line.strip(), ""
                continue
            buf += line + "\n"
            if len(buf) >= max_chars:
                chunks.append(dict(text=buf, page=pno, section=section, kind="text"))
                buf = buf[-overlap:]                      # carry context into the next chunk
        if buf.strip():
            chunks.append(dict(text=buf, page=pno, section=section, kind="text"))
        for md in tables:                                 # each table is its own chunk
            chunks.append(dict(text=md, page=pno, section=section, kind="table"))
    for i, c in enumerate(chunks):
        c["id"] = f"ar{fiscal_year}-{i:05d}"
        c["fiscal_year"] = fiscal_year
        # contextual header: helps both embeddings and keyword search
        c["embed_text"] = f"{c['section']} | page {c['page']} | {c['kind']}\n{c['text']}"
    return chunks

chunks = chunk_report("annual_report_fy2025.pdf", fiscal_year=2025)
print(len(chunks), "chunks")      # about 1,500-2,000 for a 400-page report''')
 + table(["Parser", "Strengths", "Use when"], [
    ["PyMuPDF / pdfplumber", "Free, fast, runs anywhere, page numbers and basic table detection", "Born-digital PDFs and a local proof of concept"],
    ["Azure AI Document Intelligence (layout model)", "Headings, reading order and tables returned as Markdown; handles scans", "Azure stack; feeds Azure AI Search skillsets"],
    ["Vertex AI Search layout parser", "Layout-aware chunking built into the data store", "Google Cloud stack (Topic 7)"],
    ["Elastic ingest pipelines / Unstructured", "Attachment processing, partitioning by element type", "Elastic stack, or mixed document types"],
 ])
 + note("yellow", "<strong>Watch for:</strong> multi-column layouts read in the wrong order, page headers and footers repeated on every chunk (strip them), and tables split across pages. A broken reconciliation table is the most common reason a tax question gets a wrong answer.")))

# 3 ---------------------------------------------------------------------------
T.append(("Pattern 1 — FAISS: Local Vector Search Baseline",
 "FAISS is an open-source library for similarity search over embedding vectors. It runs in-process with no server, which makes it the fastest way to build and measure a first retriever for one large document.",
 ["Embedding chunks and building a FAISS index", "Exact (Flat) vs approximate (IVF, HNSW) indexes", "Multi-query retrieval to raise recall on a broad topic", "What FAISS does not give you: keyword search, filters, security, a service"],
 SRC,
 code("python", "faiss_search.py", r'''
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("BAAI/bge-small-en-v1.5")            # 384-dim, runs on CPU
emb = model.encode([c["embed_text"] for c in chunks], batch_size=64,
                   normalize_embeddings=True).astype("float32")

index = faiss.IndexFlatIP(emb.shape[1])        # inner product on unit vectors = cosine similarity
index.add(emb)
faiss.write_index(index, "ar2025.faiss")
json.dump(chunks, open("ar2025_chunks.json", "w"))

def search(query, k=10):
    q = model.encode([query], normalize_embeddings=True).astype("float32")
    scores, ids = index.search(q, k)
    return [(float(s), chunks[i]) for s, i in zip(scores[0], ids[0]) if i != -1]

# one broad business topic = several focused queries
TAX_QUERIES = [
    "income tax expense for the year",
    "effective tax rate and what drove the change",
    "reconciliation of the statutory federal rate to the effective tax rate",
    "deferred tax assets and liabilities, valuation allowance",
    "unrecognized tax benefits and uncertain tax positions",
    "tax credits from low-income housing and renewable energy investments",
    "global minimum tax and changes in tax law",
]

def multi_search(queries, k=15):
    best = {}
    for q in queries:
        for s, c in search(q, k):
            if s > best.get(c["id"], (-1.0, None))[0]:
                best[c["id"]] = (s, c)
    return sorted(best.values(), key=lambda x: x[1]["page"])      # reading order

for s, c in multi_search(TAX_QUERIES):
    print(f"{s:.3f}  p.{c['page']:>3}  {c['kind']:5}  {c['section'][:45]}")''')
 + table(["FAISS index", "How it works", "When"], [
    ["<code>IndexFlatIP</code>", "Exact search, compares against every vector", "Up to a few hundred thousand chunks; one report is about 2,000"],
    ["<code>IndexHNSWFlat</code>", "Graph-based approximate search, no training step", "Millions of chunks, low latency"],
    ["<code>IndexIVFFlat</code> / <code>IndexIVFPQ</code>", "Clusters vectors, searches the nearest clusters; PQ compresses them", "Tens of millions of chunks, or tight memory"],
 ])
 + note("blue", "<strong>Result on the worked example:</strong> one query (&ldquo;income tax expense&rdquo;) with k=5 typically finds the MD&amp;A paragraph and part of Note 18. The seven-query version finds most of Note 18 and the risk factor, but often still misses the number-heavy tables (p.6, p.152, p.372). Embeddings capture meaning; they are weak at exact terms and numbers. Topic 4 fixes this.")
 + note("yellow", "<strong>Limits to know before production:</strong> FAISS is a library, not a database. It has no keyword search, no built-in metadata filtering beyond ID selectors, no access control, no replication and no update API beyond add and remove. Store the chunk text and metadata yourself (here, a JSON file). It is ideal for prototypes, offline batch analysis and embedding inside an app; for a shared, secured service, move to Topics 5&ndash;7.")))

# 4 ---------------------------------------------------------------------------
T.append(("Pattern 2 — Hybrid Search, Query Expansion & Re-ranking",
 "Combine keyword search (exact terms, numbers, note titles) with vector search (meaning, paraphrases), merge them with Reciprocal Rank Fusion, then re-rank the candidates with a cross-encoder. Every managed service in this module implements this same pattern.",
 ["BM25 keyword search next to FAISS", "Reciprocal Rank Fusion (RRF) to merge ranked lists", "Cross-encoder re-ranking for precision", "A business glossary for query expansion"],
 SRC,
 code("python", "hybrid_search.py", r'''
import re
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder

tok = lambda s: re.findall(r"[a-z0-9%.]+", s.lower())
bm25 = BM25Okapi([tok(c["embed_text"]) for c in chunks])

def keyword_search(query, k=50):
    scores = bm25.get_scores(tok(query))
    top = np.argsort(scores)[::-1][:k]
    return [chunks[i] for i in top if scores[i] > 0]

def rrf(*ranked_lists, k=60):
    fused = {}
    for lst in ranked_lists:
        for rank, c in enumerate(lst):
            fused.setdefault(c["id"], [0.0, c])[0] += 1.0 / (k + rank + 1)
    return [c for _, c in sorted(fused.values(), key=lambda x: -x[0])]

reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

def hybrid_search(query, k=10, candidates=40):
    vec = [c for _, c in search(query, 50)]            # FAISS, from Pattern 1
    kw = keyword_search(query, 50)
    pool = rrf(vec, kw)[:candidates]
    scores = reranker.predict([(query, c["text"]) for c in pool])
    return [pool[i] for i in np.argsort(scores)[::-1][:k]]

GLOSSARY = {   # written with the tax reporting team
    "income tax expense": ["provision for income taxes", "income tax expense", "tax expense",
                           "effective tax rate", "statutory rate", "deferred tax",
                           "valuation allowance", "unrecognized tax benefits",
                           "tax credits", "Pillar Two", "income taxes paid"],
}

def topic_search(topic, k_per_term=10):
    results = {}
    for term in GLOSSARY[topic]:
        for c in hybrid_search(term, k=k_per_term):
            results[c["id"]] = c
    return sorted(results.values(), key=lambda c: c["page"])''')
 + table(["Business term", "Words the report actually uses"], [
    ["Income tax expense", "provision for income taxes; income tax expense (benefit); tax expense"],
    ["Effective tax rate", "ETR; effective income tax rate; reconciliation to the statutory federal rate of 21%"],
    ["Deferred taxes", "deferred tax assets and liabilities; valuation allowance; temporary differences"],
    ["Uncertain tax positions", "unrecognized tax benefits; UTBs; interest and penalties on tax positions"],
    ["Tax credits", "low-income housing tax credits; renewable energy tax credits; proportional amortization"],
    ["Tax law risk", "global minimum tax; Pillar Two; changes in tax legislation"],
 ])
 + note("green", "<strong>Why hybrid wins here:</strong> keyword search finds <em>&ldquo;Note 18. Income Taxes&rdquo;</em>, <em>&ldquo;21%&rdquo;</em> and the table rows with <em>&ldquo;provision for income taxes&rdquo;</em>; vector search finds the MD&amp;A paragraph that explains <em>why the rate fell</em> without using the word &ldquo;tax expense&rdquo;. RRF needs no score tuning because it merges by rank, and the cross-encoder reads query and chunk together, so it is much more precise than either first-stage retriever.")
 + note("blue", "<strong>Query expansion options:</strong> a hand-written glossary (above, most reliable in regulated reporting), LLM-generated sub-queries (multi-query or HyDE, covered in Module [[M:m6]]), or agentic query planning by the search service itself (Foundry IQ, Topic 5).")))

# 5 ---------------------------------------------------------------------------
T.append(("Pattern 3 — Azure AI Search & Foundry IQ",
 "Azure AI Search is a managed search service with keyword, vector and hybrid search, a semantic ranker, filters, security trimming and indexers that pull documents from Azure storage. Foundry IQ adds agentic retrieval on top: an LLM plans sub-queries, runs them in parallel and returns grounded passages with references.",
 ["Index schema: text, vector, filterable metadata and a semantic configuration", "Integrated vectorization: indexer + skillset (layout, split, embed)", "Hybrid query + semantic ranker + filters", "Foundry IQ knowledge bases and agentic retrieval for broad questions"],
 SRC,
 code("python", "azure_ai_search_index.py", r'''
from azure.identity import DefaultAzureCredential
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex, SearchField, SearchFieldDataType, SimpleField, SearchableField,
    VectorSearch, HnswAlgorithmConfiguration, VectorSearchProfile,
    AzureOpenAIVectorizer, AzureOpenAIVectorizerParameters,
    SemanticConfiguration, SemanticPrioritizedFields, SemanticField, SemanticSearch)

ENDPOINT = "https://<search-service>.search.windows.net"
cred = DefaultAzureCredential()

fields = [
    SimpleField(name="id", type=SearchFieldDataType.String, key=True),
    SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
    SearchableField(name="section", type=SearchFieldDataType.String, filterable=True, facetable=True),
    SimpleField(name="page", type=SearchFieldDataType.Int32, filterable=True, sortable=True),
    SimpleField(name="kind", type=SearchFieldDataType.String, filterable=True),
    SimpleField(name="fiscal_year", type=SearchFieldDataType.Int32, filterable=True),
    SearchField(name="content_vector",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                searchable=True, vector_search_dimensions=1536,
                vector_search_profile_name="hnsw-aoai"),
]
vector_search = VectorSearch(
    algorithms=[HnswAlgorithmConfiguration(name="hnsw")],
    profiles=[VectorSearchProfile(name="hnsw-aoai", algorithm_configuration_name="hnsw",
                                  vectorizer_name="aoai")],
    vectorizers=[AzureOpenAIVectorizer(vectorizer_name="aoai",
        parameters=AzureOpenAIVectorizerParameters(
            resource_url="https://<aoai-resource>.openai.azure.com",
            deployment_name="text-embedding-3-small", model_name="text-embedding-3-small"))])
semantic = SemanticSearch(configurations=[SemanticConfiguration(
    name="ar-semantic",
    prioritized_fields=SemanticPrioritizedFields(
        title_field=SemanticField(field_name="section"),
        content_fields=[SemanticField(field_name="content")]))])

SearchIndexClient(ENDPOINT, cred).create_or_update_index(SearchIndex(
    name="annual-reports", fields=fields,
    vector_search=vector_search, semantic_search=semantic))''')
 + code("python", "azure_ai_search_query.py", r'''
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizableTextQuery

client = SearchClient("https://<search-service>.search.windows.net", "annual-reports",
                      DefaultAzureCredential())

results = client.search(
    search_text="income tax expense effective tax rate provision for income taxes",  # keyword side
    vector_queries=[VectorizableTextQuery(                                            # vector side
        text="What drove the change in the bank's effective tax rate?",
        k_nearest_neighbors=50, fields="content_vector")],
    query_type="semantic", semantic_configuration_name="ar-semantic",                 # re-rank
    filter="fiscal_year eq 2025",
    select=["id", "section", "page", "kind", "content"],
    top=15)

for r in results:
    print(f"{r['@search.reranker_score']:.2f}  p.{r['page']:>3}  {r['kind']:5}  {r['section'][:45]}")''')
 + table(["Capability", "How Azure AI Search provides it"], [
    ["Ingestion", "Indexer on Blob Storage / SharePoint / OneLake + skillset (Document Layout skill, Text Split skill, Azure OpenAI Embedding skill), or push documents with the SDK"],
    ["Hybrid search", "<code>search_text</code> + <code>vector_queries</code> in one request, merged with RRF"],
    ["Re-ranking", "Semantic ranker (<code>query_type=\"semantic\"</code>); also returns captions and highlighted answers"],
    ["Filters &amp; security", "OData filters on metadata; document-level security trimming with Entra ID groups"],
    ["Scale", "Partitions and replicas; private endpoints; managed identity to Azure OpenAI"],
 ])
 + diagram(r"""
  question: "Analyze everything the FY2025 annual report says about income tax expense"
                                         │
                                         ▼
 ┌──────────── Foundry IQ knowledge base (Azure AI Search agentic retrieval) ─────────────┐
 │ (1) query planning (LLM) splits the question into focused sub-queries:                 │
 │       - income tax expense and effective tax rate FY2025                               │
 │       - items reconciling the 21% statutory rate to the effective rate                 │
 │       - deferred tax assets, liabilities and valuation allowance                       │
 │       - unrecognized tax benefits                                                      │
 │       - tax law changes and global minimum tax risk                                    │
 │ (2) runs the sub-queries in parallel: hybrid search + semantic ranker                  │
 │ (3) merges and de-duplicates; returns grounded passages with references                │
 └───────────────────────────────────────┬────────────────────────────────────────────────┘
   knowledge sources: annual-report index · Blob (PDFs) · SharePoint (tax memos) · web
                                         ▼
         agent (Foundry Agent Service, via MCP / tool) writes the cited analysis""")
 + note("purple", "<strong>Foundry IQ in one sentence:</strong> instead of your code writing the glossary and the multi-query loop from Topic 4, a <em>knowledge base</em> in Microsoft Foundry does the query planning, parallel hybrid search, semantic ranking and merging, over one or more <em>knowledge sources</em>, and agents call it as a tool. It suits broad &ldquo;everything about X&rdquo; questions. It adds LLM tokens and latency per query, so keep plain hybrid search for simple lookups. Foundry IQ and agentic retrieval were in preview at the time of writing, and API names have changed between previews (knowledge agents became knowledge bases); check the current Azure AI Search REST/SDK version before coding against it.")))

# 6 ---------------------------------------------------------------------------
T.append(("Pattern 4 — Elasticsearch: Keyword Strength Plus Vectors",
 "Elasticsearch has the most mature keyword engine of the four options (analyzers, phrase queries, highlighting, aggregations) and adds dense vectors, semantic_text and RRF retrievers. It is a strong choice when the enterprise already runs Elastic for search or logging.",
 ["Mapping: text with analyzers, dense_vector, keyword metadata", "Hybrid with the RRF retriever (BM25 + kNN)", "Exact-phrase hunting with highlighting", "Aggregations: a map of where a topic appears in the document"],
 SRC,
 code("python", "elastic_index.py", r'''
from elasticsearch import Elasticsearch, helpers

es = Elasticsearch("https://<deployment>.es.<region>.cloud.es.io", api_key="<api-key>")

es.indices.create(index="annual-reports", mappings={"properties": {
    "content":        {"type": "text", "analyzer": "english"},
    "section":        {"type": "text", "fields": {"raw": {"type": "keyword"}}},
    "page":           {"type": "integer"},
    "kind":           {"type": "keyword"},
    "fiscal_year":    {"type": "integer"},
    "content_vector": {"type": "dense_vector", "dims": 384, "similarity": "cosine", "index": True},
}})

helpers.bulk(es, ({
    "_index": "annual-reports", "_id": c["id"],
    "content": c["embed_text"], "section": c["section"], "page": c["page"],
    "kind": c["kind"], "fiscal_year": c["fiscal_year"], "content_vector": v.tolist(),
} for c, v in zip(chunks, emb)))          # emb = bge-small vectors from Pattern 1''')
 + code("python", "elastic_query.py", r'''
q = "What drove the change in the effective income tax rate?"
qvec = model.encode([q], normalize_embeddings=True)[0].tolist()
fy = {"term": {"fiscal_year": 2025}}

# 1) hybrid: BM25 + kNN merged with Reciprocal Rank Fusion
hybrid = es.search(index="annual-reports", size=15, retriever={"rrf": {
    "retrievers": [
        {"standard": {"query": {"bool": {
            "must": {"multi_match": {"query": "income tax expense effective tax rate provision",
                                     "fields": ["content", "section^2"]}},
            "filter": fy}}}},
        {"knn": {"field": "content_vector", "query_vector": qvec,
                 "k": 50, "num_candidates": 200, "filter": fy}},
    ],
    "rank_window_size": 50}})

# 2) exact phrases, with highlighted evidence
phrases = es.search(index="annual-reports", size=20,
    query={"bool": {"filter": fy, "should": [
        {"match_phrase": {"content": "unrecognized tax benefits"}},
        {"match_phrase": {"content": "provision for income taxes"}},
        {"match_phrase": {"content": "valuation allowance"}}], "minimum_should_match": 1}},
    highlight={"fields": {"content": {"fragment_size": 200, "number_of_fragments": 2}}})

# 3) where does the topic live? count matching chunks per section
where = es.search(index="annual-reports", size=0,
    query={"bool": {"filter": fy, "must": {"match": {"content": "income tax"}}}},
    aggs={"by_section": {"terms": {"field": "section.raw", "size": 20}}})
for b in where["aggregations"]["by_section"]["buckets"]:
    print(f"{b['doc_count']:>3}  {b['key']}")''')
 + table(["Elastic feature", "Use in this example"], [
    ["<code>english</code> analyzer", "Matches tax / taxes / taxation; stems plural and tense forms"],
    ["<code>dense_vector</code> + <code>knn</code>", "Paraphrase matching, same as FAISS but inside the cluster with filters"],
    ["<code>semantic_text</code> field", "Alternative: Elastic chunks and embeds for you through an inference endpoint (ELSER or a hosted model)"],
    ["<code>rrf</code> retriever", "Built-in hybrid fusion; a <code>text_similarity_reranker</code> retriever can add a re-ranking stage"],
    ["Highlighting", "Shows the exact sentence that matched, which reviewers check against the PDF"],
    ["Aggregations", "A section-by-section map of where the topic appears, useful for the analyst before reading"],
 ])
 + note("yellow", "<strong>Check before you choose:</strong> retrievers, RRF, <code>semantic_text</code> and the inference API arrived across 8.x releases, and some are tied to Elastic Cloud or paid subscription tiers. Confirm your cluster version and license. Self-managed Elasticsearch also means your team runs the cluster: sizing, upgrades, snapshots and security.")))

# 7 ---------------------------------------------------------------------------
T.append(("Pattern 5 — Google Vertex AI Search",
 "Vertex AI Search is Google Cloud's fully managed search for enterprise documents. Point a data store at PDFs in Cloud Storage, turn on the layout parser and chunking, and query it with an API that returns ranked chunks with page spans, or generated answers with citations.",
 ["Data stores, the layout parser and document chunking", "Search apps (engines) and serving configs", "Chunk-mode search with page spans", "Answers with citations; Vertex AI RAG Engine and Vector Search as alternatives"],
 SRC,
 code("python", "vertex_ai_search.py", r'''
from google.cloud import discoveryengine_v1 as de

PROJECT, ENGINE_ID = "<project-id>", "annual-reports-app"
serving_config = (f"projects/{PROJECT}/locations/global/collections/default_collection/"
                  f"engines/{ENGINE_ID}/servingConfigs/default_search")

Spec = de.SearchRequest.ContentSearchSpec
client = de.SearchServiceClient()

resp = client.search(de.SearchRequest(
    serving_config=serving_config,
    query="What drove the change in the effective income tax rate in fiscal 2025?",
    page_size=15,
    content_search_spec=Spec(search_result_mode=Spec.SearchResultMode.CHUNKS),
))

for r in resp.results:
    ch = r.chunk
    print(f"p.{ch.page_span.page_start}-{ch.page_span.page_end}  "
          f"{ch.document_metadata.title[:30]}  {ch.content[:90]!r}")''')
 + table(["Step", "What you configure"], [
    ["1. Upload", "Annual-report PDFs to a Cloud Storage bucket (one folder per fiscal year)"],
    ["2. Data store", "Unstructured documents; <strong>layout parser</strong> on (headings, tables, reading order); <strong>chunking</strong> on with a chunk size and include-ancestor-headings so each chunk carries its section path"],
    ["3. Search app", "An engine over the data store; Enterprise edition for advanced features"],
    ["4. Query", "<code>SearchService</code> in chunk mode for RAG; the Answer API for a generated, cited answer"],
    ["5. Secure", "IAM on the app, VPC Service Controls, and data store access control where needed"],
 ])
 + note("blue", "<strong>Other Google Cloud options:</strong> <em>Vertex AI RAG Engine</em> gives a managed RAG corpus (parse, chunk, embed, retrieve) that plugs straight into Gemini; <em>Vertex AI Vector Search</em> is a low-level managed vector database when you want to control everything yourself, as with FAISS. Gemini's long context window can also read the whole report (Topic 8). In the Cloud console, Vertex AI Search sits under <em>AI Applications</em>; product names here have changed more than once, so check the current documentation.")
 + note("green", "<strong>Trade-off:</strong> Vertex AI Search needs the least code of the four patterns, because parsing, chunking, embedding, hybrid ranking and answer generation are all managed. You get less control over each stage, so measure recall on your golden set (Topic 10) rather than assuming it.")))

# 8 ---------------------------------------------------------------------------
T.append(("Section Routing, Parent-Document Retrieval & Long Context",
 "Annual reports are well structured, so use that structure. Find the right sections first, then read them whole. When a question really needs the full document, a long-context model is a valid pattern too, used deliberately.",
 ["Routing with the table of contents (find Note 18, then read all of it)", "Small-to-big: search small chunks, return the parent section", "Long-context reading: when it beats RAG, and what it costs", "Combining patterns: route, retrieve, then read"],
 SRC,
 code("python", "parent_document_retrieval.py", r'''
from collections import defaultdict

# group chunks by section once, at ingestion
sections = defaultdict(list)
for c in chunks:
    sections[c["section"]].append(c)

def small_to_big(query, k=20, max_sections=4):
    """Search small chunks for precision, return whole parent sections for completeness."""
    hits = hybrid_search(query, k=k)                       # Pattern 2
    ranked, seen = [], set()
    for c in hits:
        if c["section"] not in seen:
            seen.add(c["section"])
            ranked.append(c["section"])
    return {s: sections[s] for s in ranked[:max_sections]}

ctx = small_to_big("income tax expense and effective tax rate")
for name, parts in ctx.items():
    pages = sorted({p["page"] for p in parts})
    print(f"{name[:50]:50} pages {pages[0]}-{pages[-1]}  ({len(parts)} chunks)")''')
 + table(["Pattern", "How it works", "Best for", "Cost per question"], [
    ["Top-k chunk RAG", "Return the k best chunks", "Precise factual lookups", "Lowest (about 5k tokens)"],
    ["Section routing", "Pick sections from the table of contents (an LLM or rules), read them whole", "Well-structured documents like annual reports and 10-Ks", "Low to medium"],
    ["Small-to-big / parent document", "Match small chunks, return their parent sections", "Topics concentrated in a few sections", "Medium (about 20&ndash;40k tokens)"],
    ["Long context", "Send all 400 pages to a model with a very large context window", "One-off deep reading; checking what RAG missed", "Highest (about 250k tokens), slowest"],
 ])
 + note("purple", "<strong>Recommended for the worked example:</strong> route to <em>Note 18. Income Taxes</em> and the MD&amp;A tax section and read them whole (they hold most of the answer), then use hybrid search across the rest of the report for the scattered mentions: highlights, risk factors, income statement, quarterly data. Use a long-context pass occasionally as an audit of what retrieval missed, not on every request.")))

# 9 ---------------------------------------------------------------------------
T.append(("From Retrieval to Analysis: Structured Extraction with Citations",
 "The business does not want chunks; it wants an analysis it can check. Extract the facts into a typed schema with a page reference for every figure, validate the numbers against each other, and only then let the LLM write the narrative.",
 ["A typed schema for the analysis (Pydantic)", "Extraction with page citations for every figure", "Cross-checks: does tax expense / pretax income equal the reported rate?", "Writing the analyst memo from validated facts"],
 SRC,
 code("python", "extract_tax_facts.py", r'''
from typing import Literal, Optional
from pydantic import BaseModel
from openai import AzureOpenAI
from azure.identity import DefaultAzureCredential, get_bearer_token_provider

token_provider = get_bearer_token_provider(
    DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default")

class Figure(BaseModel):
    value: float
    unit: Literal["USD millions", "percent"]
    page: int                                  # every number must be traceable

class ReconItem(BaseModel):
    item: str                                  # e.g. "Tax credits (LIHTC, renewable energy)"
    rate_impact_pct: float                     # e.g. -2.6
    page: int

class TaxFacts(BaseModel):
    income_tax_expense: Optional[Figure]
    pretax_income: Optional[Figure]
    effective_tax_rate: Optional[Figure]
    statutory_rate_pct: Optional[float]
    reconciling_items: list[ReconItem]
    deferred_tax_assets_net: Optional[Figure]
    valuation_allowance: Optional[Figure]
    unrecognized_tax_benefits: Optional[Figure]
    drivers: list[str]                         # each sentence ends with "(p. N)"

llm = AzureOpenAI(azure_endpoint="https://<aoai-resource>.openai.azure.com",
                  api_version="2024-10-21", azure_ad_token_provider=token_provider)

def extract(context_chunks):
    ctx = "\n\n".join(f"[page {c['page']} | {c['section']}]\n{c['text']}" for c in context_chunks)
    resp = llm.beta.chat.completions.parse(
        model="gpt-4o", temperature=0, response_format=TaxFacts,
        messages=[
            {"role": "system", "content": "Extract income-tax facts for fiscal 2025 ONLY from the "
             "context. Every figure needs the page it came from. Use null if a fact is not present."},
            {"role": "user", "content": ctx}])
    return resp.choices[0].message.parsed

facts = extract(topic_search("income tax expense"))           # Pattern 2 output

# validate before anyone reads the memo
etr = facts.income_tax_expense.value / facts.pretax_income.value * 100
assert abs(etr - facts.effective_tax_rate.value) < 0.2, "ETR does not tie to expense / pretax income"
recon = facts.statutory_rate_pct + sum(i.rate_impact_pct for i in facts.reconciling_items)
assert abs(recon - facts.effective_tax_rate.value) < 0.2, "rate reconciliation does not add up"''')
 + table(["Fact (fictional)", "Value", "Page"], [
    ["Income before income taxes", "$12,480 million", "152"],
    ["Income tax expense", "$2,471 million", "152, 92"],
    ["Effective tax rate", "19.8% (21.0% statutory)", "6, 92, 270"],
    ["State and local taxes, net of federal benefit", "+2.4 pts", "270"],
    ["Tax-exempt income", "&minus;1.1 pts", "270"],
    ["Tax credits (low-income housing, renewable energy)", "&minus;2.6 pts", "270, 93"],
    ["Non-deductible FDIC assessments", "+0.4 pts", "270"],
    ["Other, net", "&minus;0.3 pts", "270"],
 ])
 + note("green", "<strong>Why the checks matter:</strong> 2,471 / 12,480 = 19.8%, and 21.0 + 2.4 &minus; 1.1 &minus; 2.6 + 0.4 &minus; 0.3 = 19.8. When the numbers tie, the extraction is very likely right; when they don't, retrieval probably missed a table or the model misread one, so the run is flagged for review instead of shipped. Financial reporting needs this kind of deterministic check on top of the LLM.")))

# 10 --------------------------------------------------------------------------
T.append(("Choosing a Pattern & Measuring Retrieval Quality",
 "Pick the pattern that fits the platform you already run, then prove it works with a small labelled golden set. Page-level recall tells the business, in its own terms, whether the system found everything.",
 ["Side-by-side comparison of the patterns", "A golden set labelled by the business (relevant pages per question)", "Page recall@k, precision and MRR", "From one report to a library: many years, many companies"],
 SRC,
 table(["", "FAISS", "Azure AI Search / Foundry IQ", "Elasticsearch", "Vertex AI Search"], [
    ["Type", "Library, in-process", "Managed service (Azure)", "Self-managed or Elastic Cloud", "Managed service (Google Cloud)"],
    ["Keyword search", "No (add BM25 yourself)", "Yes", "Yes, the strongest", "Yes"],
    ["Hybrid + re-rank", "Build it (Topic 4)", "Built in: RRF + semantic ranker", "Built in: RRF + reranker retriever", "Built in"],
    ["Parsing &amp; chunking", "Your code", "Indexer + skillsets (Document Layout)", "Ingest pipelines / <code>semantic_text</code>", "Layout parser + chunking"],
    ["Agentic retrieval", "Your code", "Foundry IQ knowledge bases", "Your code or Elastic agent tooling", "Answer API / Vertex AI agents"],
    ["Access control", "None", "Entra ID, security trimming", "Roles, document- and field-level security", "IAM, data store ACLs"],
    ["Best when", "Prototype, batch analysis, embedded use", "Microsoft / Azure enterprise, M365 content", "Elastic already in house; heavy keyword needs", "Google Cloud shop; least code"],
 ])
 + code("python", "evaluate_retrieval.py", r'''
# golden set: for each business question, the pages a tax analyst marked as relevant
GOLDEN = {
    "income tax expense": {6, 38, 92, 93, 152, 155, 268, 269, 270, 271, 272, 273, 274, 275, 372},
    "what drove the effective tax rate": {6, 92, 93, 270},
    "uncertain tax positions": {274, 275},
}

def page_recall(chunks_found, gold):
    return len({c["page"] for c in chunks_found} & gold) / len(gold)

def page_precision(chunks_found, gold):
    pages = {c["page"] for c in chunks_found}
    return len(pages & gold) / max(len(pages), 1)

retrievers = {
    "faiss top-20":        lambda q: [c for _, c in search(q, 20)],
    "hybrid + rerank":     lambda q: hybrid_search(q, k=20),
    "glossary + hybrid":   lambda q: topic_search("income tax expense"),
}
for name, fn in retrievers.items():
    for q, gold in GOLDEN.items():
        found = fn(q)
        print(f"{name:18} {q:35} recall={page_recall(found, gold):.2f} "
              f"precision={page_precision(found, gold):.2f}")''')
 + checklist([
    "Golden set of 20&ndash;50 business questions with relevant pages, labelled by the business owners (here, the tax reporting team)",
    "Target page recall agreed with the business (for example &ge; 0.95 for &ldquo;find everything&rdquo; questions)",
    "Tables parsed and checked by hand on a sample: they carry most of the numbers",
    "Metadata on every chunk: company, fiscal year, section, page, kind, so later questions can filter (&ldquo;compare FY2024 and FY2025&rdquo;)",
    "Re-index on a new report without rebuilding everything (incremental ingestion)",
    "Every figure in the output has a page citation, and numeric cross-checks run before the memo is released",
    "Cost per question tracked: embeddings, re-ranker, LLM tokens, search service units",
    "Evaluation re-run on every change to parsing, chunking, embeddings, glossary or prompts (see Module [[M:m13]], Evaluating AI Systems)",
 ])
 + note("blue", "<strong>Scaling out:</strong> the same design serves a library of reports (ten years of the bank's own reports plus peer banks' filings) by adding <code>company</code> and <code>fiscal_year</code> filters and running the extraction per report. Comparing tax rates across peers then becomes a query over a table of validated <code>TaxFacts</code> rather than a reading exercise.")))

MODULE = dict(
 id="ragsearch",
 title="RAG Design Patterns: Searching Large Documents",
 level="Intermediate", hours=16,
 goal="Solve a common business problem: find and analyze everything a very large document says about one subject. Start with FAISS, add hybrid search and re-ranking, then implement the same design on Azure AI Search with Foundry IQ, Elasticsearch and Google Vertex AI Search, and compare them on recall, cost and effort. The worked example is income tax expense in a 400-page bank annual report.",
 lab="Take a public bank annual report (300+ pages) and build the income-tax retriever four ways: FAISS, local hybrid + re-ranking, and two managed services of your choice from Azure AI Search, Elasticsearch and Vertex AI Search. Label a golden set of relevant pages for five tax questions, compare page recall@20 and cost per question, then extract TaxFacts with page citations and confirm the effective-tax-rate checks tie out.",
 topics=T,
)
