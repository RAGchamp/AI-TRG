# AI Training for Enterprise IT Professionals

A free, self-paced AI training course for experienced Enterprise IT professionals: software developers, data engineers, business analysts, project managers, QA professionals, Scrum masters, product owners and solution architects.

**Live site: https://ragchamp.github.io/AI-TRG/**

## Why this course

AI agents are only as good as the context they are given. People who have spent years on large, complicated IT initiatives already know the systems, the data, the business rules and the reasons projects fail. That experience is context. This course adds the AI skills, so you can become the **AI Amplifier** in your organization and help it use AI in the right way: useful, safe and at the right cost.

Enterprises are adopting AI in two major ways, and the course prepares you for both:

1. **Agentic AI-driven software delivery.** Coding agents write, test and review software; people make sure the agents get the right context, the result is quality software, and it is delivered at optimal cost.
2. **Agentic AI to automate business workflows.** For example, a loan officer's 3-hour data-entry task for a complex loan application becomes about 15 minutes with an agentic workflow assisting them.

Worked examples and labs use financial-services use cases (credit cards, mortgages, auto loans, retirement planning).

## What's on the site

| Page | What it is |
|---|---|
| [Home](https://ragchamp.github.io/AI-TRG/) | Pick your role and see the modules and topics that matter for it |
| [Course](https://ragchamp.github.io/AI-TRG/COURSE/course.html) | The full curriculum: 21 modules, about 170 topics, about 280 hours |
| [Articles](https://ragchamp.github.io/AI-TRG/#articles) | 7 hands-on MLOps playbooks with complete worked examples |
| [AI Books Library](https://ragchamp.github.io/AI-TRG/AI-BOOKS/AI-BOOKS.html) | The 21 reference books (with chapters) that course topics cite |

## Course modules

| Phase | Modules |
|---|---|
| Foundations & MLOps | 1 Python & PySpark Fundamentals · 2 Foundations of AI & ML · 3 Deep Learning · 4 ML Systems Design & Classic MLOps · 5 MLOps in Practice · 6 Databricks with Snowflake Data |
| Generative AI | 7 LLMs & Transformers · 8 Prompt Engineering · 9 RAG · 10 RAG Design Patterns: Searching Large Documents · 11 Fine-Tuning · 12 Generative Media |
| Agentic AI | 13 AI Agents · 14 Multi-Agent Systems · 15 Model Context Protocol (MCP) · 16 AI-Assisted Development with Claude Code |
| Production | 17 Evaluating AI Systems · 18 Architecture, Deployment & LLMOps · 19 Responsible AI, Security & Governance · 20 Strategy, Product, Teams & Careers |
| Capstone | 21 Capstone Projects |

Each topic lists the book, author and chapters where you can study it in depth, or is marked **General** when it is course-authored material.

## Repository layout

```
index.html              landing page (role picker, articles, link to the books library)
COURSE/
  course.html           the full course
  source/               Python generators for course.html and index.html
ARTICLES/               the hands-on playbooks (ARTICLE-1 ... ARTICLE-7)
AI-BOOKS/
  AI-BOOKS.html         the reference books library
  source/               books.json and the script that builds AI-BOOKS.html
```

## Updating the site

The HTML pages are generated. Edit the Python sources, rebuild, then push:

```bash
cd COURSE/source
python build_index.py     # rebuilds COURSE/course.html and index.html
cd ../..
git add -A
git commit -m "Update course"
git push                  # GitHub Pages republishes in about a minute
```

- Course content: `COURSE/source/build_course.py` and the `module_*.py` files
- Landing page, role descriptions and the articles table: `COURSE/source/build_index.py`
- New article: add `ARTICLES/ARTICLE-<n>-<NAME>.html` and a short label in `SHORT` in `build_index.py`

The course generators need Python 3.10+ and use only the standard library. The pages load Bootstrap and highlight.js from a CDN.
