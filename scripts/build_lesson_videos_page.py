#!/usr/bin/env python3
"""Build the public lesson-videos page from videos/lessons.json.

Run from the repository root:

    python3 scripts/build_lesson_videos_page.py

This writes aubie_ai_video.html as static HTML so the page works with
JavaScript turned off. To add a posted Facebook, Instagram, or WhatsApp
lesson, add one object in videos/lessons.json and run this script, then
commit the JSON, any new video files, and the regenerated HTML.

The same posted lesson should also be added to the portal Lesson Library
once that checkout is recovered; this script only builds the public page.
"""

from __future__ import annotations

import json
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "videos" / "lessons.json"
OUT_PATH = ROOT / "aubie_ai_video.html"


def card(item: dict) -> str:
    for key in ("id", "tag", "title", "video", "summary", "try_it"):
        if not item.get(key):
            raise SystemExit(f"lesson {item.get('id')!r} is missing {key}")
    orientation = item.get("orientation") or "landscape"
    poster = item.get("poster") or ""
    poster_attr = f'\n           poster="{escape(poster, quote=True)}"' if poster else ""
    sheet = item.get("family_night") or ""
    sheet_html = ""
    if sheet:
        sheet_html = (
            f'    <p class="sheet"><a href="{escape(str(sheet), quote=True)}">'
            "Print the Family Money Night sheet</a></p>\n"
        )
    return f"""  <section class="lesson {escape(orientation)}" id="{escape(item['id'], quote=True)}">
    <span class="tag">{escape(item['tag'])}</span>
    <h2>{escape(item['title'])}</h2>
    <video controls preload="metadata" playsinline{poster_attr}>
      <source src="{escape(item['video'], quote=True)}" type="video/mp4">
      Your browser can't play this video.
    </video>
    <p>{escape(item['summary'])}</p>
    <div class="try"><strong>Try it as a family:</strong> {escape(item['try_it'])}</div>
{sheet_html}  </section>
"""


def build(data: dict) -> str:
    page = data["page"]
    lessons = data["lessons"]
    more = data.get("more_reels") or []
    extra_links = ""
    for ref in page.get("references") or []:
        href = ref.get("href") or ""
        label = ref.get("label") or ""
        if not href or not label:
            raise SystemExit("a page reference needs href and label")
        extra_links += f' · <a href="{escape(href, quote=True)}">{escape(label)}</a>'
    parts = [card(item) for item in lessons]
    if more:
        parts.append(f'  <h2 class="more">{escape(page.get("more_heading") or "More family reels")}</h2>\n')
        parts.extend(card(item) for item in more)
    body = "".join(parts)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(page['title'])}</title>
<meta name="description" content="{escape(page['description'], quote=True)}" />
<link rel="canonical" href="{escape(page['canonical'], quote=True)}" />
<link rel="icon" href="favicon.ico" sizes="any" />
<style>
  :root {{ --navy:#0b1a33; --gold:#d4a73a; --ink:#f4f1e8; --muted:#b9c2d3; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--navy); color:var(--ink);
         font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; line-height:1.55; }}
  header {{ text-align:center; padding:28px 16px 8px; }}
  header h1 {{ margin:0; font-size:1.6rem; letter-spacing:.04em; color:var(--gold); }}
  header p {{ margin:6px 0 0; color:var(--muted); }}
  .top-nav {{ text-align:center; padding:12px 16px 0; font-size:.9rem; }}
  .top-nav a {{ color:var(--gold); text-decoration:none; }}
  .top-nav a:hover {{ text-decoration:underline; }}
  main {{ max-width:900px; margin:0 auto; padding:16px; }}
  .lesson {{ background:rgba(255,255,255,.04); border:1px solid rgba(212,167,58,.35);
            border-radius:14px; padding:18px; margin-bottom:28px; }}
  .tag {{ display:inline-block; font-size:.8rem; color:var(--navy); background:var(--gold);
         border-radius:999px; padding:2px 10px; font-weight:600; }}
  .lesson h2 {{ margin:10px 0 12px; font-size:1.3rem; }}
  h2.more {{ color:var(--gold); font-size:1.25rem; margin:8px 0 20px; text-align:center; }}
  video {{ width:100%; border-radius:10px; background:#000; display:block; }}
  .lesson.portrait video {{ max-width:420px; margin:0 auto; }}
  .lesson p {{ color:var(--muted); }}
  .try {{ border-left:3px solid var(--gold); padding:6px 12px; margin-top:12px; }}
  .try strong {{ color:var(--ink); }}
  .sheet {{ margin-top:12px; }}
  .sheet a {{ color:var(--gold); }}
  footer {{ text-align:center; color:var(--muted); font-size:.85rem; padding:20px 16px 40px; }}
  footer a {{ color:inherit; }}
</style>
</head>
<body>
<header>
  <nav class="top-nav"><a href="./">Home</a> · Lesson videos · <a href="bookshelf.html">Bookshelf</a>{extra_links}</nav>
  <h1>{escape(page['heading'])}</h1>
  <p>{escape(page['subhead'])}</p>
</header>
<main>
{body}</main>
<footer>AUBIEETERNAL Institute · Learning together, for every age. · <a href="./">Home</a> · <a href="https://aubieeternal-institute.org/">aubieeternal-institute.org</a></footer>
</body>
</html>
"""


def main() -> int:
    data = json.loads(JSON_PATH.read_text())
    missing = []
    for item in list(data.get("lessons") or []) + list(data.get("more_reels") or []):
        for key in ("video", "poster"):
            rel = item.get(key)
            if rel and not (ROOT / rel).is_file():
                missing.append(rel)
    if missing:
        raise SystemExit("missing files:\n  " + "\n  ".join(missing))
    OUT_PATH.write_text(build(data))
    print(f"wrote {OUT_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
