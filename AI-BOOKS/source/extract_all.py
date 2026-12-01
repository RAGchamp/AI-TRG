"""Transcribe every page of AI-Books.pdf with the Web-App extractor (Claude mode).
Results land in Web-App\\cache\\AI-Books.claude\\page-NNN.txt (cached pages are skipped)."""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

WEB_APP = Path(r"C:\Daya\RAGchamp\PDF-EXTRACT-APP\Web-App")
sys.path.insert(0, str(WEB_APP))
import extractor  # noqa: E402

PDF = WEB_APP.parent / "INPUT-DOCS" / "AI-Books.pdf"
OUT = Path(__file__).with_name("extract_all_result.json")

count = extractor.page_count(PDF)
results, cost, started = {}, 0.0, time.time()
with ThreadPoolExecutor(max_workers=4) as pool:
    futures = {pool.submit(extractor.extract_page, PDF, i, "claude"): i + 1 for i in range(count)}
    for n, fut in enumerate(as_completed(futures), 1):
        pno = futures[fut]
        r = fut.result()
        results[pno] = r["source"]
        cost += r["cost_usd"]
        print(f"[{n}/{count}] page {pno}: {r['source']}  (cost so far ${cost:.2f}, {time.time()-started:.0f}s)",
              flush=True)

OUT.write_text(json.dumps({"sources": results, "cost_usd": round(cost, 2)}, indent=1), encoding="utf-8")
print("DONE", json.dumps({s: list(results.values()).count(s) for s in set(results.values())}), f"${cost:.2f}")
