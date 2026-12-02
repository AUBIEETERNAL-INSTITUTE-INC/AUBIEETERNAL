#!/usr/bin/env python3
"""Build the draft page about what tools do with your words.

The page is static. It does not load scripts, fonts, or other sites.
Quotes stay in the source file. The page uses short sentences.

    python3 scripts/build_ai_words_page.py
"""

from __future__ import annotations

import json
import re
import sys
from html import escape, unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = ROOT / "data" / "ai-words" / "sources.json"
OUT_PATH = ROOT / "ai-words.html"

MONTHS = (
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
MARKS = {
    "yes": "✓ Yes",
    "no": "✕ No",
    "depends": "! It depends",
    "unconfirmed": "? We could not confirm this",
}
FORBIDDEN = re.compile(
    r"\b(safe|unsafe|secure|dangerous|best|worst|recommend)\b",
    re.IGNORECASE,
)
JARGON = re.compile(
    r"\b(hash|json|api|token|regex|model|dataset)\b",
    re.IGNORECASE,
)


def long_date(iso: str) -> str:
    year, month, day = (int(part) for part in iso.split("-"))
    return f"{MONTHS[month]} {day}, {year}"


def visible_text(html: str) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", html)
    return " ".join(unescape(no_tags).split())


def text_outside_details(html: str) -> str:
    without = re.sub(r"<details\b[^>]*>.*?</details>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    return visible_text(without)


def _check_words(html: str) -> None:
    whole = visible_text(html)
    hit = FORBIDDEN.search(whole)
    if hit:
        raise SystemExit(f"page contains a forbidden word: {hit.group(0)}")
    outside = text_outside_details(html)
    hit = JARGON.search(outside)
    if hit:
        raise SystemExit(f"main view contains jargon: {hit.group(0)}")


def _claim_block(claim: dict, mark: str) -> str:
    return (
        f'<p class="mark">{escape(mark)}</p>\n'
        f'<p class="answer">{escape(claim["answer"])}</p>\n'
        f'<p class="src"><a href="{escape(claim["url"], quote=True)}">Company\'s page</a></p>\n'
        f'<p class="when">Checked on {escape(long_date(claim["checked_on"]))}</p>\n'
    )


def build(data: dict) -> str:
    checked = long_date(data["checked_on"])
    recheck = long_date(data["recheck_by"])
    questions = data.get("questions") or []
    labels = {item["id"]: item["label"] for item in questions}
    cards: list[str] = []
    rows: list[str] = []
    detail_items: list[str] = []
    for tool in data.get("tools") or []:
        blocks = []
        cells = [
            f"<td>{escape(tool['name'])}</td>",
            f"<td>{escape(tool['plan'])}</td>",
        ]
        for question in questions:
            qid = question["id"]
            claim = tool["claims"][qid]
            mark = MARKS[claim["category"]]
            blocks.append(
                "<section class=\"q\">\n"
                f"<h3>{escape(labels[qid])}</h3>\n"
                + _claim_block(claim, mark)
                + "</section>\n"
            )
            cells.append("<td>\n" + _claim_block(claim, mark) + "</td>")
            detail_items.append(
                f"<li>{escape(tool['name'])}, {escape(qid)}: {escape(claim['evidence'])}</li>"
            )
        family = tool["family_step"]
        family_html = (
            '<p class="mark">→ Read it yourself</p>\n'
            f'<p class="answer">{escape(family["text"])}</p>\n'
            f'<p class="src"><a href="{escape(family["url"], quote=True)}">Company\'s page</a></p>\n'
            f'<p class="when">Checked on {escape(long_date(family["checked_on"]))}</p>\n'
        )
        blocks.append(
            "<section class=\"q family\">\n"
            "<h3>What a family should do</h3>\n"
            + family_html
            + "</section>\n"
        )
        cells.append("<td>\n" + family_html + "</td>")
        cards.append(
            f'<article class="tool-card" id="tool-{escape(tool["id"], quote=True)}">\n'
            f"<h2>{escape(tool['name'])}</h2>\n"
            f"<p class=\"plan\">Plan checked: {escape(tool['plan'])}</p>\n"
            + "".join(blocks)
            + "</article>\n"
        )
        rows.append("<tr>\n" + "\n".join(cells) + "\n</tr>\n")
    if cards:
        card_html = "".join(cards)
        head_cells = "".join(f"<th>{escape(item['label'])}</th>" for item in questions)
        table_html = (
            "<table>\n<thead>\n<tr>"
            "<th>Tool</th><th>Plan checked</th>"
            + head_cells
            + "<th>What a family should do</th>"
            "</tr>\n</thead>\n<tbody>\n"
            + "".join(rows)
            + "</tbody>\n</table>\n"
        )
    else:
        card_html = '<p class="empty">No tool is listed yet.</p>\n'
        table_html = ""
    details = (
        "<ul>\n" + "\n".join(detail_items) + "\n</ul>\n" if detail_items else "<p>No lines are listed yet.</p>\n"
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>What AI tools do with your words</title>
<link rel="icon" href="favicon.ico" sizes="any" />
<style>
  :root {{ --navy:#0b1a33; --gold:#d4a73a; --ink:#f4f1e8; --muted:#b9c2d3; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--navy); color:var(--ink);
         font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
         font-size:1.2rem; line-height:1.6; }}
  main {{ max-width:52rem; margin:0 auto; padding:1.25rem 1rem 3rem; }}
  h1 {{ color:var(--gold); font-size:2rem; line-height:1.25; margin:0.4rem 0 1rem; }}
  h2 {{ font-size:1.6rem; margin:0 0 0.6rem; }}
  h3 {{ font-size:1.15rem; margin:0 0 0.4rem; }}
  a {{ color:var(--gold); }}
  .draft, .draft-words {{ margin:0; font-weight:700; letter-spacing:0.03em; }}
  .draft {{ color:var(--gold); font-size:1.3rem; }}
  .open {{ font-size:1.35rem; }}
  .howto, .local, .tool-card {{ background:rgba(255,255,255,.04);
         border:1px solid rgba(212,167,58,.45); border-radius:14px;
         padding:1.1rem 1rem; margin:1.25rem 0; }}
  .tool-card {{ margin-bottom:1.75rem; }}
  .plan, .when, .src {{ color:var(--muted); }}
  .mark {{ font-weight:700; margin-bottom:0.2rem; }}
  .q {{ margin-top:1.1rem; }}
  .wide {{ display:none; }}
  table {{ width:100%; border-collapse:collapse; font-size:1rem; }}
  th, td {{ border:1px solid rgba(212,167,58,.35); padding:0.7rem; vertical-align:top; }}
  footer {{ color:var(--muted); padding-bottom:2rem; }}
  footer p {{ margin:0.4rem 0; }}
  @media (min-width: 900px) {{
    .cards {{ display:none; }}
    .wide {{ display:block; overflow-x:auto; }}
  }}
</style>
</head>
<body>
<main>
<p class="draft">! Draft</p>
<p class="draft-words">DRAFT: NOT FOR PUBLISH</p>
<h1>What AI tools do with your words</h1>
<p class="open">Here is what each tool says it does with your words, checked on {escape(checked)}.</p>
<section class="howto">
<h2>How to read this</h2>
<ul>
<li>Each line is what that company's own page says, for the plan named on the card.</li>
<li>A line can differ for another plan, another country, or a later date.</li>
<li>If a line says we could not confirm it, do not treat that line as an answer.</li>
</ul>
</section>
<aside class="local">
<p>A tool that runs on your own computer does not send your words to a company. That is one reason the Institute teaches local computing.</p>
</aside>
<div class="cards">
{card_html}</div>
<div class="wide">
{table_html}</div>
<details>
<summary>Show details</summary>
<p>A local model on your own computer does not send your words to a company. That is one reason the Institute teaches local computing.</p>
<p>Each line below names the saved page text used for that check.</p>
{details}
</details>
<footer>
<p>Policies change. Check the company's page before you decide.</p>
<p>This is not legal advice.</p>
<p>Recheck by {escape(recheck)}.</p>
<p>Spot something out of date? Tell us</p>
<p>AUBIEETERNAL Institute</p>
</footer>
</main>
</body>
</html>
"""
    _check_words(html)
    return html


def main() -> int:
    data = json.loads(DEFAULT_DATA.read_text(encoding="utf-8"))
    OUT_PATH.write_text(build(data), encoding="utf-8")
    print(f"wrote {OUT_PATH.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
