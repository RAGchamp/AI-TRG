"""Build C:\\Daya\\RAGchamp\\AI-TRG\\index.html: the landing page with the AI Amplifier message and a
role picker that shows the matching course modules from COURSE/course.html.
Module and role data come from build_course.py, so the page stays in sync with the course
(importing build_course also rebuilds course.html)."""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_course as bc

OUT = r"C:/Daya/RAGchamp/AI-TRG/index.html"
COURSE = "COURSE/course.html"

# how each role's existing IT experience becomes an AI-amplifier strength
AMPLIFIER = {
 "Software Developers": "You know the codebase, its conventions and its traps. Turn that into the specs, project memory and tools that make coding agents write code your team would accept.",
 "Data Engineers": "You know where the data really lives, what it means and how it breaks. Turn that into governed, well-described data and search indexes that keep AI answers grounded.",
 "Business Analysts": "You know the business rules, the exceptions and why processes are the way they are. Turn that into workflow maps and acceptance criteria that agents can follow.",
 "Project Managers": "You know how large initiatives slip and where the risk hides. Turn that into AI plans with realistic costs, controls and measurable outcomes.",
 "QA Professionals": "You know how systems fail in production. Turn that into evaluation sets, LLM judges and guardrails that catch AI failures before users do.",
 "Scrum Masters": "You know how teams actually deliver. Turn that into a way of working where people and agents share the backlog without losing quality.",
 "Product Owners": "You know what users need and what success looks like. Turn that into agentic products with clear metrics and the right human-in-the-loop steps.",
 "Solution Architects": "You know the integrations, non-functional requirements and security constraints. Turn that into agent platforms that are reliable, observable and affordable.",
}
# modules every role takes, in addition to the role's core modules
ROOT = r"C:/Daya/RAGchamp/AI-TRG/"

def _text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()

# articles: every ARTICLE-N-*.html in ARTICLES, with a short label (under 20 characters) as the link text
SHORT = {
 "AUTOML-BASICS": "AutoML Basics",
 "CHAMP-VS-CHALL-DATABRICKS": "Champ vs Challenger",
 "HOW-TO-PRODUCTIONIZE-ML-MODEL-IN-DATABRICKS": "ML in Databricks",
 "HOW-TO-PRODUCTIONIZE-RAG-APP-IN-AZURE-AKS": "RAG App on AKS",
 "ML-METHODS": "ML Methods",
 "ML-MODEL-FILES-GUIDE": "Model File Formats",
 "MLOPS-VS-DATASCIENTIST": "DS vs MLOps Roles",
}
articles = []
for fn in os.listdir(ROOT + "ARTICLES"):
    m = re.match(r"ARTICLE-(\d+)-(.*)\.html$", fn)
    if not m: continue
    src = open(ROOT + "ARTICLES/" + fn, encoding="utf-8").read()
    title = _text(re.search(r"<title>(.*?)</title>", src, re.S).group(1))
    label = SHORT.get(m.group(2)) or title[:19].rstrip()     # new articles: add a label to SHORT
    assert len(label) < 20, label
    articles.append((int(m.group(1)), fn, label, title))
articles.sort()
article_rows = "".join(
    f'<tr><td class="text-center fw-bold">{n}</td>'
    f'<td><a class="fw-semibold" href="ARTICLES/{fn}" target="_blank" rel="noopener" title="{html.escape(t)}">{html.escape(lb)}</a></td></tr>'
    for n, fn, lb, t in articles)

COMMON = ["m4", "m5", "m15", "m17"]   # LLMs, prompt & context engineering, responsible AI, capstone

mods = []
for i, m in enumerate(bc.MODULES, 1):
    mods.append({"id": m["id"], "num": i, "title": m["title"], "level": m["level"], "hours": m["hours"],
                 "goal": m["goal"], "topics": [t[0] for t in m["topics"]]})
roles = [{"name": n, "desc": d, "core": ms, "amp": AMPLIFIER[n]}
         for ic, n, d, ms in bc.AUD_ROLES]
assert all(m in bc._num for r in roles for m in r["core"]) and all(m in bc._num for m in COMMON)
DATA = json.dumps({"modules": mods, "roles": roles, "common": COMMON, "course": COURSE},
                  ensure_ascii=False).replace("</", "<\\/")

page = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI Amplifier Training</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<style>
  :root{ --biz-blue:#0d6efd; --biz-blue-dark:#084298; --biz-yellow:#ffc107; --biz-green:#198754; --biz-purple:#6f42c1;
         --nav-blue:#04264d; --nav-yellow:#ffd60a; --azure:#0078d4; }
  body{ background:#f7f8fa; margin:0; }
  .topnav{ position:sticky; top:0; z-index:1030; background:var(--nav-blue); color:var(--nav-yellow);
    padding:.9rem 1.5rem; display:flex; justify-content:space-between; align-items:center; gap:1rem;
    box-shadow:0 .15rem .5rem rgba(0,0,0,.25); }
  .topnav .brand{ display:inline-flex; align-items:center; text-decoration:none; }
  .topnav .brand-logo{ height:44px; width:auto; display:block; }
  .topnav .tagline{ font-weight:600; font-size:1.05rem; color:var(--nav-yellow); letter-spacing:.15em; word-spacing:.6em; font-style:italic; }
  @media (max-width:576px){ .topnav{ flex-direction:column; text-align:center; gap:.4rem; padding:.75rem 1rem; } }
  html{ scroll-behavior:smooth; } section[id]{ scroll-margin-top:90px; }

  .amp-box{ background:#ffe066; border:3px solid var(--biz-yellow); border-radius:.75rem; color:#1f2328;
    box-shadow:0 .25rem .9rem rgba(0,0,0,.12); }
  .amp-kicker{ font-size:.75rem; font-weight:700; letter-spacing:.12em; text-transform:uppercase; color:var(--nav-blue); }
  .amp-box h1{ color:var(--nav-blue); }
  .eq-card{ background:#fff; border-radius:.6rem; padding:1rem 1.1rem; height:100%; box-shadow:0 .1rem .35rem rgba(0,0,0,.1); }
  .eq-card h3{ font-size:1rem; font-weight:700; color:var(--nav-blue); margin-bottom:.4rem; }
  .eq-card ul{ padding-left:1.1rem; margin-bottom:0; font-size:.9rem; }
  .eq-op{ font-size:2rem; font-weight:800; color:var(--nav-blue); display:flex; align-items:center; justify-content:center; }
  .eq-result{ background:var(--nav-blue); color:#fff; }
  .eq-result h3{ color:var(--nav-yellow); }
  .amp-does li{ margin-bottom:.3rem; }

  .section-title{ display:inline-flex; align-items:center; gap:.6rem; padding-bottom:.4rem; border-bottom:3px solid var(--azure); margin-bottom:1rem; }
  .step-num{ display:inline-flex; align-items:center; justify-content:center; width:2.2rem; height:2.2rem; border-radius:50%;
    background:var(--biz-yellow); color:#2b2b2b; font-weight:700; flex:none; }

  .about-box{ background:#fde2ec; border:2px solid #f5a3c0; border-radius:.6rem; padding:.9rem 1.1rem; }
  .about-box h1{ font-size:1.05rem; font-weight:700; color:#8a1f4a; margin-bottom:.4rem; }
  .about-box p{ font-size:.92rem; color:#3b2a31; }
  .about-box a{ color:#b0185a; font-weight:700; }
  .role-table{ border:2px solid var(--nav-blue); }
  .role-table > :not(caption) > * > *{ background-color:#dbeafe; border:2px solid var(--nav-blue); }
  .role-table td{ width:50%; padding:0; vertical-align:middle; }
  .role-label{ display:flex; align-items:flex-start; gap:.75rem; padding:.85rem 1rem; cursor:pointer; margin:0; height:100%; }
  .role-label:hover{ background:#c3dafe; }
  .role-check{ width:1.3rem; height:1.3rem; margin-top:.15rem; flex:none; border:2px solid var(--nav-blue); }
  .role-table .role-cell.selected{ background-color:#fff3bf; box-shadow:inset 0 0 0 2px var(--biz-yellow); }
  @media (max-width:576px){ .role-table td{ display:block; width:100%; } }
  .eq-card.eq-blue{ background:#dbeafe; color:#0b2545; }
  .eq-card.eq-blue h3{ color:var(--nav-blue); }
  .articles-table thead th{ background:var(--nav-blue); color:var(--nav-yellow); }
  .articles-table td{ vertical-align:top; }
  .articles-table a{ color:var(--nav-blue); }
  .books-box{ background:#fff; border:4px solid var(--azure); border-radius:.75rem; box-shadow:0 .25rem .9rem rgba(0,0,0,.1); }
  .badge-mod{ background:var(--nav-blue); color:var(--nav-yellow); }
  .mod-card{ background:#fff; border-radius:.5rem; overflow:hidden; box-shadow:0 .15rem .5rem rgba(0,0,0,.12); margin-bottom:1rem; }
  .mod-bar{ background:var(--nav-blue); color:#5BF527; font-weight:700; padding:.55rem 1.1rem; display:flex; justify-content:space-between; gap:1rem; flex-wrap:wrap; }
  .mod-bar a{ color:#5BF527; text-decoration:none; } .mod-bar a:hover{ text-decoration:underline; }
  .mod-bar .meta{ color:#e6edf3; font-weight:400; font-size:.85rem; }
  .mod-body{ padding:.9rem 1.2rem; }
  .mod-body ol{ font-size:.9rem; margin-bottom:.5rem; columns:2; column-gap:2rem; }
  @media (max-width:768px){ .mod-body ol{ columns:1; } }
  .tag-core{ background:var(--biz-yellow); color:#1f2328; }
  .tag-common{ background:#e7f1ff; color:var(--biz-blue-dark); }
  .summary-box{ border-left:5px solid var(--biz-green); }
  .mini-head{ font-size:.75rem; font-weight:700; text-transform:uppercase; letter-spacing:.08em; color:var(--biz-blue-dark); margin-bottom:.35rem; }
  footer{ background:var(--nav-blue); }
  footer a{ color:var(--nav-yellow); }
</style>
</head>
<body>

<div class="topnav">
  <a class="brand" href="index.html"><img class="brand-logo" src="COURSE/logo.svg" alt="RAG Champ"></a>
  <div class="tagline">AI TRAINING COURSE</div>
</div>

<main class="container py-4">

  <!-- 1. PINK INTRO -->
  <section id="amplifier" class="about-box mb-4">
    <h1>Become the AI Amplifier in your organization</h1>
    <p class="mb-2">For experienced Enterprise IT professionals. AI agents are only as good as the context they are given. You have spent years on large, complicated IT initiatives: you know the systems, the data, the business rules, the integrations and the reasons projects fail. <strong>That experience is context, and it is exactly what AI is missing.</strong> Add AI skills to it and you can make AI work for your enterprise the right way: useful, safe and at the right cost.</p>
    <a href="#find-path">&darr; Find your learning path</a>
  </section>

  <!-- 2. ROLE PICKER -->
  <section id="find-path" class="mb-4">
    <h2 class="h4 fw-bold mb-1" style="color:var(--nav-blue);">Find your learning path</h2>
    <p class="mb-3" id="role-prompt">Select your role (choose one), then click <strong>Display related modules</strong>.</p>
    <form id="role-form" novalidate>
      <div class="table-responsive">
        <table class="table table-bordered role-table mb-0" aria-describedby="role-prompt">
          <tbody id="role-rows"></tbody>
        </table>
      </div>
      <div class="d-flex flex-wrap align-items-center gap-3 mt-3">
        <button type="submit" class="btn btn-primary fw-bold px-4" id="show-btn">Display related modules</button>
        <span id="form-msg" class="text-danger small" role="alert"></span>
      </div>
    </form>
  </section>

  <section id="results" class="mb-3" hidden>
    <h2 class="section-title"><span id="results-title">Your course plan</span></h2>
    <div id="results-body" aria-live="polite"></div>
  </section>

  <p class="mb-5"><a class="fw-bold fs-5" href="__COURSE__" target="_blank" rel="noopener" id="all-link">Show all modules &#8599;</a></p>

  <!-- 3. AMPLIFIER EQUATION -->
  <section id="why" class="amp-box p-4 p-lg-5 mb-5">
    <h2 class="h4 fw-bold mb-3" style="color:var(--nav-blue);">Your experience + AI skills = AI used the right way</h2>
    <div class="row g-3 align-items-stretch mb-4">
      <div class="col-lg">
        <div class="eq-card eq-blue">
          <h3>What you already have</h3>
          <ul>
            <li>Deep knowledge of enterprise systems and data</li>
            <li>Business rules, edge cases and exceptions</li>
            <li>Experience with regulation, security and audit</li>
            <li>A feel for what breaks large programs</li>
          </ul>
        </div>
      </div>
      <div class="col-lg-auto eq-op" aria-hidden="true">+</div>
      <div class="col-lg">
        <div class="eq-card eq-blue">
          <h3>What this course adds</h3>
          <ul>
            <li>LLMs, prompt and context engineering</li>
            <li>RAG, AI agents, multi-agent systems and MCP</li>
            <li>Evaluation, LLMOps and responsible AI</li>
            <li>Databricks, Snowflake and cloud deployment</li>
          </ul>
        </div>
      </div>
      <div class="col-lg-auto eq-op" aria-hidden="true">=</div>
      <div class="col-lg">
        <div class="eq-card eq-result">
          <h3>What your enterprise gets</h3>
          <ul>
            <li>AI aimed at the problems that matter</li>
            <li>Agents given the right context, so output is right first time</li>
            <li>Quality, risk and cost kept under control</li>
            <li>Teams that adopt AI instead of fighting it</li>
          </ul>
        </div>
      </div>
    </div>

    <div class="mini-head" style="color:var(--nav-blue);">What an AI Amplifier does</div>
    <ul class="amp-does mb-0">
      <li><strong>Supplies the context.</strong> Turns tribal knowledge into specs, data descriptions and tools that agents can use.</li>
      <li><strong>Chooses the right problems.</strong> Knows where AI pays off and where a simple rule or report is better.</li>
      <li><strong>Keeps AI honest.</strong> Brings testing, governance and cost discipline from years of enterprise delivery.</li>
      <li><strong>Multiplies the team.</strong> Helps colleagues work alongside AI, so the whole team delivers more.</li>
    </ul>
  </section>

  <!-- 4. ARTICLES -->
  <section id="articles" class="mb-5 text-center">
    <h2 class="fs-6 fw-normal mb-3"><strong>Articles</strong>: Hands-on playbooks with complete, worked financial-services examples. Each opens in a new tab.</h2>
    <div class="table-responsive">
      <table class="table table-bordered table-striped bg-white articles-table mb-0 mx-auto text-start" style="max-width:420px;">
        <thead><tr><th class="text-center" style="width:7rem;">Article #</th><th>Article</th></tr></thead>
        <tbody>__ARTICLE_ROWS__</tbody>
      </table>
    </div>
  </section>

  <!-- 5. AI BOOKS -->
  <section id="books" class="books-box p-4 mb-5">
    <div class="d-flex flex-wrap align-items-center justify-content-between gap-3">
      <div>
        <h2 class="h5 fw-bold mb-1" style="color:var(--nav-blue);">&#128218; AI Books Library</h2>
        <p class="mb-0">__NBOOKS__ reference books on AI engineering, LLMs, RAG, agents, MCP and evaluation, with their chapters. Every course topic cites the book, author and chapters where you can study it in depth.</p>
      </div>
      <a class="btn btn-primary fw-bold px-4" href="AI-BOOKS/AI-BOOKS.html" target="_blank" rel="noopener">Open the AI Books library &#8599;</a>
    </div>
  </section>
</main>

<footer class="text-white py-4">
  <div class="container text-center small">
    AI Training for Enterprise IT Professionals &mdash; <a href="__COURSE__" target="_blank" rel="noopener">full course material</a>.
  </div>
</footer>

<script>
const DATA = __DATA__;
const byId = Object.fromEntries(DATA.modules.map(m => [m.id, m]));
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const link = id => `${DATA.course}#${id}`;
const slug = s => s.toLowerCase().replace(/[^a-z]+/g, "-");

// role table: 4 rows x 2 columns, one checkbox per role (single choice)
const rows = [];
for (let i = 0; i < DATA.roles.length; i += 2) rows.push(DATA.roles.slice(i, i + 2).map((r, k) => [r, i + k]));
document.getElementById("role-rows").innerHTML = rows.map(row => "<tr>" + row.map(([r, i]) => `
  <td class="role-cell">
    <label class="role-label" for="role-${i}">
      <input class="form-check-input role-check" type="checkbox" name="role" id="role-${i}" value="${i}">
      <span><span class="fw-bold d-block">${esc(r.name)}</span><span class="small text-muted">${esc(r.desc)}</span></span>
    </label>
  </td>`).join("") + "</tr>").join("");

const checks = [...document.querySelectorAll(".role-check")];
checks.forEach(c => c.addEventListener("change", () => {
  if (c.checked) checks.forEach(o => { if (o !== c) o.checked = false; });   // only one role at a time
  checks.forEach(o => o.closest("td").classList.toggle("selected", o.checked));
  document.getElementById("form-msg").textContent = "";
}));

document.getElementById("all-link").innerHTML = `Show all ${DATA.modules.length} modules &#8599;`;

function moduleCard(m, tag) {
  const tagHtml = tag === "core"
    ? '<span class="badge tag-core ms-2">Core for your role</span>'
    : '<span class="badge tag-common ms-2">Every role</span>';
  return `
  <div class="mod-card">
    <div class="mod-bar">
      <span><a href="${link(m.id)}">Module ${m.num} &mdash; ${esc(m.title)}</a>${tagHtml}</span>
      <span class="meta">${esc(m.level)} · ${m.hours} h · ${m.topics.length} topics</span>
    </div>
    <div class="mod-body">
      <p class="mb-2">${esc(m.goal)}</p>
      <div class="mini-head">Topics</div>
      <ol>${m.topics.map(t => `<li>${esc(t)}</li>`).join("")}</ol>
      <a class="small fw-semibold" href="${link(m.id)}">Study Module ${m.num} in the course &rarr;</a>
    </div>
  </div>`;
}

function showRole(i, scroll) {
  const r = DATA.roles[i];
  if (!r) return;
  const core = r.core.map(id => byId[id]).sort((a, b) => a.num - b.num);
  const common = DATA.common.filter(id => !r.core.includes(id)).map(id => byId[id]).sort((a, b) => a.num - b.num);
  const hours = [...core, ...common].reduce((a, m) => a + m.hours, 0);
  const path = [...core, ...common].sort((a, b) => a.num - b.num)
    .map(m => `<a class="badge badge-mod text-decoration-none me-1" href="${link(m.id)}">M${m.num}</a>`).join("");

  document.getElementById("results-title").textContent = `Course plan for ${r.name}`;
  document.getElementById("results-body").innerHTML = `
    <div class="card shadow-sm summary-box mb-4"><div class="card-body">
      <div class="mini-head">Your AI Amplifier angle</div>
      <p class="mb-3">${esc(r.amp)}</p>
      <div class="row g-3 small">
        <div class="col-md-4"><strong>${core.length}</strong> core modules for your role</div>
        <div class="col-md-4"><strong>${common.length}</strong> modules every role takes</div>
        <div class="col-md-4">about <strong>${hours} hours</strong> in total</div>
      </div>
      <div class="mt-3"><span class="mini-head me-2">Suggested order</span>${path}</div>
    </div></div>
    <h3 class="h5 fw-bold mb-3">Core modules for ${esc(r.name)}</h3>
    ${core.map(m => moduleCard(m, "core")).join("")}
    ${common.length ? `<h3 class="h5 fw-bold mt-4 mb-3">Modules every role takes</h3>${common.map(m => moduleCard(m, "common")).join("")}` : ""}
    <p class="mt-3 mb-0">Want to go further? The <a href="${DATA.course}" target="_blank" rel="noopener">full course</a> has all ${DATA.modules.length} modules.</p>`;

  const sec = document.getElementById("results");
  sec.hidden = false;
  history.replaceState(null, "", "#" + slug(r.name));
  if (scroll) sec.scrollIntoView({behavior: "smooth", block: "start"});
}

document.getElementById("role-form").addEventListener("submit", e => {
  e.preventDefault();
  const sel = checks.find(c => c.checked);
  const msg = document.getElementById("form-msg");
  if (!sel) { msg.textContent = "Please select your role first."; return; }
  msg.textContent = "";
  showRole(+sel.value, true);
});

// open directly with a role in the URL, e.g. index.html#data-engineers
const fromHash = DATA.roles.findIndex(r => "#" + slug(r.name) === location.hash);
if (fromHash >= 0) {
  checks[fromHash].checked = true;
  checks[fromHash].closest("td").classList.add("selected");
  showRole(fromHash, false);
}
</script>
</body>
</html>
'''
page = (page.replace("__DATA__", DATA).replace("__COURSE__", COURSE)
        .replace("__ARTICLE_ROWS__", article_rows).replace("__NBOOKS__", str(len(bc.books))))
open(OUT, "w", encoding="utf-8").write(page)
print("written", OUT, "| roles", len(roles), "| modules", len(mods))
