"""Build C:\\Daya\\RAGchamp\\AI-BOOKS\\AI-BOOKS.html from books.json."""
import html
import json
from pathlib import Path

HERE = Path(__file__).parent
BOOKS = json.loads((HERE / "books.json").read_text(encoding="utf-8"))
OUT = Path(r"C:\Daya\RAGchamp\AI-BOOKS\AI-BOOKS.html")

# The RAG Champ logo from Evals-for-Coding-Agents/Github-website/logo.svg, inlined
LOGO = """<svg class="brand-logo" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 48" role="img" aria-label="RAG Champ logo">
  <circle cx="24" cy="24" r="19" fill="#5BF527"/>
  <path d="M24,5 A19,19 0 0,0 24,43 A9.5,9.5 0 0,0 24,24 A9.5,9.5 0 0,1 24,5 Z" fill="#FA0C00"/>
  <text x="58" y="33" font-family="'Segoe UI', Verdana, Arial, sans-serif" font-weight="700" font-size="26" letter-spacing="0.3" fill="#ffd60a">RAG Champ</text>
</svg>"""

e = html.escape


def chapter_label(num, title):
    """'Chapter 1 | Title', 'Appendix A | Title', or just the title when unnumbered."""
    if not num:
        return e(title)
    kind = "Appendix" if num.isalpha() else "Chapter"
    return f'<span class="ch-num">{kind} {e(num)}</span>{e(title)}'


def chapter_body(ch):
    """One <tbody> per chapter: a deep-blue header row, then one row per section/sub-section."""
    num = (ch.get("number") or "").strip()
    rows = [f'<tr class="chapter-row"><td>{chapter_label(num, ch.get("title", ""))}</td></tr>']
    for s in ch.get("sections") or []:
        rows.append(f'<tr class="section-row"><td>{e(s.get("title", ""))}</td></tr>')
        for sub in s.get("subsections") or []:
            rows.append(f'<tr class="sub-row"><td>{e(sub)}</td></tr>')
    return '<tbody class="chapter">' + "".join(rows) + "</tbody>"


def book_box(n, b):
    rows, current_part, last_num = [], None, None
    for ch in b["chapters"]:
        part = (ch.get("part") or "").strip()
        if part and part != current_part:
            rows.append(f'<tbody class="marker"><tr class="part-row"><td>{e(part)}</td></tr></tbody>')
            last_num = None                     # numbering may restart in a new part
        current_part = part or current_part
        num = (ch.get("number") or "").strip()
        if num.isdigit():
            if last_num is not None and int(num) > last_num + 1:
                missing = (f"Chapter {last_num + 1}" if int(num) == last_num + 2
                           else f"Chapters {last_num + 1}&ndash;{int(num) - 1}")
                rows.append(f'<tbody class="marker"><tr class="gap-row"><td>{missing}: not in the '
                            f'photographed contents pages</td></tr></tbody>')
            last_num = int(num)
        rows.append(chapter_body(ch))
    sub = f'<div class="book-sub">{e(b["subtitle"])}</div>' if b.get("subtitle") else ""
    auth = f'<div class="book-auth">{e(b["authors"])}</div>' if b.get("authors") else ""
    count = len([c for c in b["chapters"] if (c.get("number") or "").strip()])
    return f"""
  <section class="book" id="book-{n}">
    <div class="book-head">
      <span class="book-no">{n}</span>
      <div class="book-meta">
        <h2>{e(b["title"])}</h2>{sub}{auth}
      </div>
      <span class="book-count">{count} chapters</span>
    </div>
    <div class="table-wrap">
      <table class="toc">{''.join(rows)}
      </table>
    </div>
  </section>"""


def main():
    books = [BOOKS[k] for k in sorted(BOOKS, key=int)]
    boxes = "".join(book_box(i, b) for i, b in enumerate(books, 1))
    jump = "".join(f'<tr><td class="bk-no">{i}</td>'
                   f'<td><a href="#book-{i}">{e(b["title"])}</a></td></tr>'
                   for i, b in enumerate(books, 1))
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI BOOKS</title>
<style>
  :root {{
    --nav-blue:#04264d; --nav-yellow:#ffd60a;
    --box-bg:#efe2cc; --box-border:#c9a97c; --box-head:#e3cfae;
    --ink:#2b2118; --muted:#7a6a58; --row-alt:#f6eddf;
  }}
  * {{ box-sizing:border-box; }}
  html {{ scroll-behavior:smooth; scroll-padding-top:90px; }}
  body {{ margin:0; background:#f7f8fa; color:var(--ink);
         font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif; line-height:1.45; }}

  /* Sticky top nav: same look as the Evals for Coding Agents site */
  .topnav {{ position:sticky; top:0; z-index:1030; background:var(--nav-blue); color:var(--nav-yellow);
            padding:.9rem 1.5rem; display:flex; justify-content:space-between; align-items:center;
            box-shadow:0 .15rem .5rem rgba(0,0,0,.25); }}
  .topnav .brand {{ display:inline-flex; align-items:center; text-decoration:none; }}
  .topnav .brand-logo {{ height:44px; width:auto; display:block; }}
  .topnav .tagline {{ font-weight:600; font-size:1.05rem; color:var(--nav-yellow);
                     letter-spacing:.15em; word-spacing:.6em; font-style:italic; }}
  @media (max-width:576px) {{
    .topnav {{ flex-direction:column; text-align:center; gap:.15rem; padding:.75rem 1rem; }}
  }}

  main {{ max-width:1200px; margin:0 auto; padding:1.5rem 1rem 3rem; }}
  .intro {{ display:flex; flex-wrap:wrap; gap:.75rem 1.5rem; align-items:center; justify-content:space-between;
           margin-bottom:1rem; }}
  .intro p {{ margin:0; color:var(--muted); }}
  .search {{ padding:.55rem .8rem; border:1px solid var(--box-border); border-radius:.4rem; min-width:260px;
            font:inherit; background:#fff; }}
  /* Light-green list of all books, linking to each book's box */
  .book-list {{ margin-bottom:1.75rem; border-radius:.6rem; overflow:hidden;
               border:1px solid #9fd39b; box-shadow:0 .1rem .35rem rgba(20,80,20,.1); }}
  table.book-index {{ width:100%; border-collapse:collapse; background:#e8f7e4; font-size:.95rem; }}
  table.book-index th {{ background:#bfe8b8; color:#123d12; text-align:left; padding:.6rem .9rem;
                        border-bottom:1px solid #9fd39b; }}
  table.book-index td {{ padding:.45rem .9rem; border-top:1px solid #c6e7c1; }}
  table.book-index tbody tr:nth-child(even) td {{ background:#dbf2d6; }}
  table.book-index tbody tr:hover td {{ background:#c9ecc2; }}
  table.book-index .bk-no {{ width:6.5rem; text-align:center; font-weight:700; color:#1f5c1f; }}
  table.book-index a {{ color:#0b4a8b; font-weight:600; text-decoration:none; }}
  table.book-index a:hover {{ text-decoration:underline; }}

  .book {{ background:var(--box-bg); border:1px solid var(--box-border); border-radius:.6rem;
          margin-bottom:1.5rem; box-shadow:0 .1rem .35rem rgba(60,40,10,.12); overflow:hidden; }}
  .book-head {{ display:flex; gap:.9rem; align-items:center; padding:.9rem 1.1rem;
               background:var(--box-head); border-bottom:1px solid var(--box-border); }}
  .book-no {{ flex:none; width:2.3rem; height:2.3rem; border-radius:50%; background:var(--nav-blue);
             color:var(--nav-yellow); display:grid; place-items:center; font-weight:700; }}
  .book-meta {{ flex:1; min-width:0; }}
  .book-meta h2 {{ margin:0; font-size:1.25rem; }}
  .book-sub {{ font-style:italic; color:var(--muted); font-size:.95rem; }}
  .book-auth {{ font-size:.85rem; font-weight:600; color:#5a4630; margin-top:.15rem; }}
  .book-count {{ flex:none; font-size:.8rem; color:var(--muted); white-space:nowrap; }}

  .table-wrap {{ padding:.9rem 1.1rem 1.1rem; overflow-x:auto; }}
  table.toc {{ width:100%; border-collapse:collapse; background:#fffaf2; font-size:.92rem; }}
  table.toc td {{ border:1px solid var(--box-border); padding:.45rem .8rem; vertical-align:top; }}
  /* Each chapter starts with a deep-blue row in yellow, like the top bar */
  tr.chapter-row td {{ background:var(--nav-blue); color:var(--nav-yellow); font-weight:700;
                      font-size:1rem; border-color:var(--nav-blue); padding:.6rem .8rem; }}
  .ch-num {{ margin-right:.6rem; padding-right:.6rem; border-right:2px solid rgba(255,214,10,.5);
            letter-spacing:.03em; }}
  tr.section-row td {{ padding-left:1.4rem; }}
  tr.sub-row td {{ padding-left:2.8rem; color:#5a4a3a; font-size:.86rem; }}
  tbody.chapter tr:nth-child(odd):not(.chapter-row) td {{ background:var(--row-alt); }}
  tr.part-row td {{ background:#fff3b0; color:#000; font-weight:700; font-style:italic; letter-spacing:.04em;
                   text-align:center; text-transform:uppercase; font-size:.85rem; }}
  tr.gap-row td {{ background:#fff; color:var(--muted); font-style:italic; font-size:.85rem;
                  text-align:center; }}
  .muted {{ color:var(--muted); }}
  mark {{ background:#ffe56b; padding:0; }}
  .hidden {{ display:none !important; }}
  @media (max-width:640px) {{
    .book-count {{ display:none; }}
    tr.sub-row td {{ padding-left:2rem; }}
  }}
  footer {{ background:var(--nav-blue); color:#fff; text-align:center; padding:1.2rem; font-size:.85rem; }}
</style>
</head>
<body>

<div class="topnav">
  <a class="brand" href="#">{LOGO}</a>
  <div class="tagline">AI BOOKS</div>
</div>

<main>
  <div class="intro">
    <p>Contents of the {len(books)} AI/ML books I have read &mdash; chapter titles and what each chapter covers.</p>
    <input class="search" id="search" type="search" placeholder="Search chapters and topics...">
  </div>
  <nav class="book-list" aria-label="Books">
    <table class="book-index" id="jump">
      <thead><tr><th class="bk-no">Book#</th><th>Book Title</th></tr></thead>
      <tbody>{jump}</tbody>
    </table>
  </nav>
  {boxes}
</main>

<footer>AI BOOKS &middot; {len(books)} books &middot; {sum(len([c for c in b["chapters"] if (c.get("number") or "").strip()]) for b in books)} chapters</footer>

<script>
  // Search: show only books/chapters whose text matches.
  const input = document.getElementById("search");
  const books = [...document.querySelectorAll(".book")];
  const jumpLinks = [...document.querySelectorAll("#jump tbody tr")];
  input.addEventListener("input", () => {{
    const q = input.value.trim().toLowerCase();
    books.forEach((book, i) => {{
      const title = book.querySelector(".book-head").textContent.toLowerCase();
      const bookHit = !q || title.includes(q);
      let any = bookHit;
      book.querySelectorAll("tbody.chapter").forEach(ch => {{
        // A matching book or chapter title shows the whole chapter;
        // otherwise only the matching rows are shown under their chapter row.
        const chapterHit = bookHit || ch.querySelector(".chapter-row").textContent.toLowerCase().includes(q);
        let rowsHit = false;
        ch.querySelectorAll("tr:not(.chapter-row)").forEach(tr => {{
          const hit = chapterHit || tr.textContent.toLowerCase().includes(q);
          tr.classList.toggle("hidden", !hit);
          if (hit) rowsHit = true;
        }});
        const show = chapterHit || rowsHit;
        ch.classList.toggle("hidden", !show);
        if (show) any = true;
      }});
      book.querySelectorAll("tbody.marker").forEach(m => m.classList.toggle("hidden", !bookHit));
      book.classList.toggle("hidden", !any);
      jumpLinks[i].classList.toggle("hidden", !any);
    }});
  }});
</script>
</body>
</html>
"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print("wrote", OUT, len(page), "bytes,", len(books), "books")


if __name__ == "__main__":
    main()
