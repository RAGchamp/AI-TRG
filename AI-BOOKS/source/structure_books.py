"""Turn each book's transcribed contents pages into structured JSON with `claude -p`.

Book k = its cover page up to the page before the next cover. Claude reads the cover
image (title/author) and the transcribed contents text, and returns JSON.
Output: books.json next to this script. Re-running skips books already done.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WEB_APP = Path(r"C:\Daya\RAGchamp\PDF-EXTRACT-APP\Web-App")
sys.path.insert(0, str(WEB_APP))
import config  # noqa: E402

CACHE = WEB_APP / "cache" / "AI-Books.claude"
HERE = Path(__file__).parent
OUT = HERE / "books.json"
PAGE_COUNT = 143

PROMPT = """Read the image file {cover} in the current folder: it is the front cover of a book.

Below is the transcribed table of contents of that book (from photos, so it may contain [?] marks and stray characters).

Return ONLY a JSON object (no code fences, no commentary) with this shape:
{{
  "title": "book title exactly as on the cover",
  "subtitle": "subtitle from the cover, or empty string",
  "authors": "author name(s) as on the cover, or empty string",
  "chapters": [
    {{
      "part": "the Part this chapter belongs to, e.g. 'Part I. Foundations', or empty string",
      "number": "chapter number as printed, e.g. '1', 'A', or empty string for unnumbered items such as Preface",
      "title": "chapter title",
      "sections": [ {{"title": "section heading", "subsections": ["sub-heading", "..."]}} ]
    }}
  ]
}}

Rules:
- Leave out ALL page numbers (arabic and roman), dot leaders and running headers/footers such as "viii | Table of Contents".
- Keep every chapter and every section/sub-section heading, in order. Two levels under a chapter is enough: deeper headings go into "subsections".
- Front and back matter: keep Preface, Foreword, Introduction, Conclusion, Appendices, Glossary and Afterword as their own entries (empty "number"). Leave out the Table of Contents itself, Index, Bibliography, References, Acknowledgments, About the Author(s), Colophon and copyright pages.
- Fix obvious transcription noise in words (e.g. "Pitfells" -> "Pitfalls") but never invent headings. Drop "[?]" marks.
- If the contents pages repeat an entry across a page break, keep it once.

Transcribed contents pages:
{toc}
"""


def page_text(pno):
    f = CACHE / f"page-{pno:03d}.txt"
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def is_picture(pno):
    return page_text(pno).upper().startswith("[PICTURE PAGE]")


def cover_image(pno):
    for ext in ("jpeg", "jpg", "png"):
        f = CACHE / f"page-{pno:03d}.{ext}"
        if f.exists():
            return f.name
    raise FileNotFoundError(f"no image for page {pno}")


def books():
    covers = [p for p in range(1, PAGE_COUNT + 1) if is_picture(p)]
    out = []
    for i, cover in enumerate(covers):
        end = (covers[i + 1] - 1) if i + 1 < len(covers) else PAGE_COUNT
        toc = [(p, page_text(p)) for p in range(cover + 1, end + 1)]
        toc = [(p, t) for p, t in toc if t and t.lower() != "[blank page]"]
        out.append({"index": i + 1, "cover": cover, "pages": [p for p, _ in toc],
                    "toc": "\n\n".join(f"--- PDF page {p} ---\n{t}" for p, t in toc)})
    return out


def parse_json(text):
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if m:
        text = m.group(1)
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def structure(book):
    prompt = PROMPT.format(cover=cover_image(book["cover"]), toc=book["toc"])
    args = [config.CLAUDE_EXE, "-p", "--tools", "Read", "--no-session-persistence",
            "--output-format", "json", "--effort", "low"]
    last = None
    for _ in range(2):
        r = subprocess.run(args, input=prompt, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=600, cwd=str(CACHE))
        try:
            data = json.loads(r.stdout or "{}")
            result = parse_json(data.get("result") or "")
            result.update(cover_page=book["cover"], toc_pages=book["pages"],
                          cost_usd=round(float(data.get("total_cost_usd") or 0), 4))
            return result
        except (ValueError, KeyError) as exc:
            last = f"{exc}: {(r.stdout or r.stderr)[:300]}"
    raise RuntimeError(f"book {book['index']} (cover p{book['cover']}) failed: {last}")


def main():
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    todo = [b for b in books() if str(b["cover"]) not in done]
    print(f"{len(done)} done, {len(todo)} to do", flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for book, fut in zip(todo, [pool.submit(structure, b) for b in todo]):
            try:
                res = fut.result()
            except Exception as exc:          # keep going; report at the end
                print("FAILED", exc, flush=True)
                continue
            done[str(book["cover"])] = res
            OUT.write_text(json.dumps(done, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"cover p{book['cover']}: {res['title']} - {len(res['chapters'])} chapters "
                  f"(${res['cost_usd']})", flush=True)
    print("DONE", len(done), "books")


if __name__ == "__main__":
    main()
