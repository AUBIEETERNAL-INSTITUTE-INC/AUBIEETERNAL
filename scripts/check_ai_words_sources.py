#!/usr/bin/env python3
"""Check the AI-words source file.

validate is offline. It checks links, dates, and that each quote is in the
saved page text whose sha256 is recorded.

refetch is online. It downloads each company page again and reports quotes
that are no longer in the page text. It never edits the source file.

From the repository root:

    python3 scripts/check_ai_words_sources.py validate --evidence DIR
    python3 scripts/check_ai_words_sources.py refetch
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = ROOT / "data" / "ai-words" / "sources.json"
QUESTION_IDS = ("keep", "read", "teach", "delete", "children")
CATEGORIES = {"yes", "no", "depends", "unconfirmed"}
UNCONFIRMED_ANSWER = "We could not confirm this. Check the company's page"


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript"}:
            self.skip += 1
        if tag in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr", "section", "article"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self.skip:
            self.skip -= 1
        if tag in {"p", "li", "h1", "h2", "h3", "h4", "tr", "section"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_to_text(raw: str) -> str:
    parser = TextExtractor()
    try:
        parser.feed(raw)
    except Exception:
        return ""
    lines = []
    for line in "".join(parser.parts).splitlines():
        clean = " ".join(line.split())
        if clean:
            lines.append(clean)
    return "\n".join(lines) + ("\n" if lines else "")


def _host_ok(url: str, domains: list, allow_http: bool) -> bool:
    if not isinstance(url, str) or not url:
        return False
    parsed = urlparse(url)
    if parsed.username or parsed.password:
        return False
    if parsed.scheme == "https":
        pass
    elif allow_http and parsed.scheme == "http":
        pass
    else:
        return False
    host = (parsed.hostname or "").lower()
    allowed = {str(item).lower() for item in domains}
    return host in allowed


def _date_ok(value: str) -> bool:
    if not isinstance(value, str) or len(value) != 10:
        return False
    year, month, day = value.split("-") if value.count("-") == 2 else ("", "", "")
    return len(year) == 4 and year.isdigit() and month.isdigit() and day.isdigit()


def validate(data: dict, evidence_dir: Path, allow_http: bool = False) -> list[str]:
    errors: list[str] = []
    evidence_dir = Path(evidence_dir)
    if not isinstance(data, dict):
        return ["source file is not an object"]
    if not _date_ok(str(data.get("checked_on", ""))):
        errors.append("checked_on is missing or not a date")
    if not _date_ok(str(data.get("recheck_by", ""))):
        errors.append("recheck_by is missing or not a date")
    questions = data.get("questions")
    if not isinstance(questions, list):
        errors.append("questions list is missing")
        qids: list[str] = []
    else:
        qids = [item.get("id") for item in questions if isinstance(item, dict)]
        if qids != list(QUESTION_IDS):
            errors.append("questions are not the five expected ids in order")
    tools = data.get("tools")
    if not isinstance(tools, list):
        return errors + ["tools list is missing"]
    for tool in tools:
        if not isinstance(tool, dict):
            errors.append("a tool entry is not an object")
            continue
        name = str(tool.get("id") or tool.get("name") or "?")
        domains = tool.get("domains")
        if not isinstance(domains, list) or not domains:
            errors.append(f"{name}: domain list is missing")
            domains = []
        family = tool.get("family_step")
        if not isinstance(family, dict):
            errors.append(f"{name}: family step is missing")
        else:
            if not str(family.get("text") or "").strip():
                errors.append(f"{name}: family step text is empty")
            if not _host_ok(str(family.get("url") or ""), domains, allow_http):
                errors.append(f"{name}: family step link is missing, not https, or off the company domain")
            if not _date_ok(str(family.get("checked_on") or "")):
                errors.append(f"{name}: family step date is missing")
        claims = tool.get("claims")
        if not isinstance(claims, dict):
            errors.append(f"{name}: claims are missing")
            continue
        if list(claims) != list(QUESTION_IDS):
            errors.append(f"{name}: claims are not the five questions in order")
        for qid in QUESTION_IDS:
            claim = claims.get(qid)
            label = f"{name} {qid}"
            if not isinstance(claim, dict):
                errors.append(f"{label}: missing")
                continue
            category = claim.get("category")
            if category not in CATEGORIES:
                errors.append(f"{label}: category is not yes, no, depends, or unconfirmed")
            answer = str(claim.get("answer") or "")
            quote = claim.get("quote")
            if quote is None:
                quote = ""
            if not isinstance(quote, str):
                errors.append(f"{label}: quote is not text")
                quote = ""
            url = str(claim.get("url") or "")
            if not _host_ok(url, domains, allow_http):
                errors.append(f"{label}: link is missing, not https, or off the company domain")
            if not _date_ok(str(claim.get("checked_on") or "")):
                errors.append(f"{label}: date is missing")
            evidence_name = str(claim.get("evidence") or "")
            if not evidence_name or "/" in evidence_name or ".." in evidence_name:
                errors.append(f"{label}: evidence file name is missing or not a plain file name")
                continue
            evidence_path = evidence_dir / evidence_name
            if not evidence_path.is_file():
                errors.append(f"{label}: evidence file is missing")
                continue
            raw = evidence_path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if digest != str(claim.get("sha256") or ""):
                errors.append(f"{label}: evidence sha256 does not match the saved file")
            text = raw.decode("utf-8")
            if category == "unconfirmed":
                if answer != UNCONFIRMED_ANSWER:
                    errors.append(f"{label}: unconfirmed answer text is wrong")
                if quote and quote not in text:
                    errors.append(f"{label}: quote is not in the evidence file")
            else:
                if not quote.strip():
                    errors.append(f"{label}: a confirmed line needs a quote")
                elif quote not in text:
                    errors.append(f"{label}: quote is not in the evidence file")
                if answer == UNCONFIRMED_ANSWER or not answer.strip():
                    errors.append(f"{label}: confirmed answer is empty or uses the unconfirmed sentence")
    return errors


def refetch(data: dict, fetch) -> list[str]:
    """Return lines whose quotes are missing from a fresh download. Do not edit data."""
    missing: list[str] = []
    for tool in data.get("tools") or []:
        if not isinstance(tool, dict):
            continue
        name = str(tool.get("id") or "?")
        claims = tool.get("claims") or {}
        if not isinstance(claims, dict):
            continue
        for qid, claim in claims.items():
            if not isinstance(claim, dict):
                continue
            quote = str(claim.get("quote") or "")
            if not quote:
                continue
            url = str(claim.get("url") or "")
            try:
                fresh = fetch(url)
            except Exception as exc:
                missing.append(f"{name} {qid}: could not refetch ({type(exc).__name__})")
                continue
            if quote not in fresh:
                missing.append(f"{name} {qid}: quote no longer appears")
    return missing


def curl_fetch(url: str) -> str:
    proc = subprocess.run(
        ["curl", "-sL", "--max-time", "40", "-A", "AUBIEETERNAL-ai-words-check", "-w", "\n%{http_code}", url],
        check=False,
        capture_output=True,
    )
    body = proc.stdout or b""
    # The status code is the last line added by -w. Keep the page bytes before it.
    if b"\n" in body:
        page, status = body.rsplit(b"\n", 1)
    else:
        page, status = body, b""
    code = status.decode("ascii", "replace").strip()
    if code != "200":
        raise RuntimeError("bad-status")
    return html_to_text(page.decode("utf-8", "replace"))


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check AI-words company-page claims.")
    parser.add_argument("command", choices=("validate", "refetch"))
    parser.add_argument("--data", default=str(DEFAULT_DATA))
    parser.add_argument("--evidence", default="")
    parser.add_argument("--allow-http", action="store_true")
    args = parser.parse_args(argv)
    data_path = Path(args.data)
    before = data_path.read_bytes()
    data = _load(data_path)
    if args.command == "validate":
        if not args.evidence:
            print("validate needs --evidence DIR", file=sys.stderr)
            return 2
        errors = validate(data, Path(args.evidence), allow_http=args.allow_http)
        for line in errors:
            print(line)
        if data_path.read_bytes() != before:
            print("validate edited the source file", file=sys.stderr)
            return 1
        print(f"{len(errors)} problem(s)")
        return 1 if errors else 0
    missing = refetch(data, curl_fetch)
    for line in missing:
        print(line)
    if data_path.read_bytes() != before:
        print("refetch edited the source file", file=sys.stderr)
        return 1
    print(f"{len(missing)} line(s) to look at")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
