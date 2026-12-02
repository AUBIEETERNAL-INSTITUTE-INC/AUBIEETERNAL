"""Draft page: what tools do with your words. Fake pages only. No live network."""

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATE = "2026-12-02"
UNCONFIRMED = "We could not confirm this. Check the company's page"
JARGON = {"hash", "json", "api", "token", "regex", "model", "dataset"}


def load(module_name: str, filename: str):
    path = ROOT / "scripts" / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


checker = load("check_ai_words_sources", "check_ai_words_sources.py")
builder = load("build_ai_words_page", "build_ai_words_page.py")


def write_evidence(folder: Path, name: str, text: str) -> str:
    (folder / name).write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def one_tool(folder: Path, quote: str = "Kept for thirty days.", category: str = "depends"):
    digest = write_evidence(folder, "sample.txt", "Intro.\n" + quote + "\nEnd.\n")
    claim = {
        "category": category,
        "answer": "The company says the words stay for thirty days."
        if category != "unconfirmed"
        else UNCONFIRMED,
        "quote": "" if category == "unconfirmed" else quote,
        "url": "https://help.openai.com/policies/example",
        "checked_on": DATE,
        "evidence": "sample.txt",
        "sha256": digest,
    }
    claims = {}
    for qid in ("keep", "read", "teach", "delete", "children"):
        claims[qid] = dict(claim)
    if category != "unconfirmed":
        claims["read"] = dict(claim, category="yes", answer="The company says some staff may look.")
        claims["teach"] = dict(claim, category="no", answer="The company says it does not use the words to teach the tool.")
        claims["delete"] = dict(claim, category="yes", answer="You can delete a chat.")
        claims["children"] = dict(claim, category="unconfirmed", answer=UNCONFIRMED, quote="")
    return {
        "checked_on": DATE,
        "recheck_by": "2027-03-02",
        "questions": [
            {"id": "keep", "label": "Does it keep what you type, and for how long?"},
            {"id": "read", "label": "Can people at the company read it?"},
            {"id": "teach", "label": "Is it used to teach the tool, and can you switch that off?"},
            {"id": "delete", "label": "Can you delete your chats?"},
            {"id": "children", "label": "Is it different for children or accounts for under-13s?"},
        ],
        "tools": [
            {
                "id": "sample",
                "name": "Sample Tool",
                "plan": "A personal account. Kept for security reasons on this fake page.",
                "domains": ["help.openai.com"],
                "family_step": {
                    "text": "Read the company's page with a grown-up, then decide what your family will type.",
                    "url": "https://help.openai.com/policies/example",
                    "checked_on": DATE,
                },
                "claims": claims,
            }
        ],
    }


def test_line_without_a_url_fails(tmp_path):
    data = one_tool(tmp_path)
    data["tools"][0]["claims"]["keep"]["url"] = ""
    errors = checker.validate(data, tmp_path)
    assert any("keep" in line and "link" in line for line in errors)


def test_quote_missing_from_evidence_fails(tmp_path):
    data = one_tool(tmp_path)
    data["tools"][0]["claims"]["keep"]["quote"] = "This sentence was never on the page."
    errors = checker.validate(data, tmp_path)
    assert any("keep" in line and "quote" in line for line in errors)


def test_non_https_and_off_domain_fail(tmp_path):
    data = one_tool(tmp_path)
    data["tools"][0]["claims"]["keep"]["url"] = "http://help.openai.com/policies/example"
    errors = checker.validate(data, tmp_path)
    assert any("keep" in line and "link" in line for line in errors)
    data = one_tool(tmp_path)
    data["tools"][0]["claims"]["delete"]["url"] = "https://example.com/privacy"
    errors = checker.validate(data, tmp_path)
    assert any("delete" in line and "link" in line for line in errors)


def test_confirmed_line_needs_a_quote(tmp_path):
    data = one_tool(tmp_path)
    data["tools"][0]["claims"]["keep"]["quote"] = ""
    errors = checker.validate(data, tmp_path)
    assert any("keep" in line and "quote" in line for line in errors)


def test_valid_fake_file_passes(tmp_path):
    data = one_tool(tmp_path)
    assert checker.validate(data, tmp_path) == []


def test_unconfirmed_line_never_says_yes_or_no(tmp_path):
    data = one_tool(tmp_path, category="unconfirmed")
    data["tools"][0]["id"] = "meta"
    data["tools"][0]["name"] = "Meta AI"
    assert checker.validate(data, tmp_path) == []
    html = builder.build(data)
    card = re.search(r'<article class="tool-card" id="tool-meta">.*?</article>', html, re.S).group(0)
    text = builder.visible_text(card)
    assert UNCONFIRMED in text
    assert not re.search(r"\b(yes|no)\b", text, re.I)


def test_page_has_no_forbidden_words(tmp_path):
    html = builder.build(one_tool(tmp_path))
    assert builder.FORBIDDEN.search(builder.visible_text(html)) is None


def test_builder_rejects_a_forbidden_word(tmp_path):
    data = one_tool(tmp_path)
    data["tools"][0]["claims"]["keep"]["answer"] = "This is the best choice for a family."
    try:
        builder.build(data)
    except SystemExit as exc:
        assert "best" in str(exc)
    else:
        raise AssertionError("forbidden word was allowed on the page")


def test_zero_tools_and_eight_tools(tmp_path):
    empty = {
        "checked_on": DATE,
        "recheck_by": "2027-03-02",
        "questions": [],
        "tools": [],
    }
    html = builder.build(empty)
    assert "DRAFT: NOT FOR PUBLISH" in html
    assert "Here is what each tool says it does with your words, checked on December 2, 2026." in html
    assert "No tool is listed yet." in html
    base = one_tool(tmp_path)
    tools = []
    for index, name in enumerate(
        ["ChatGPT", "Gemini", "Claude", "Copilot", "Grok", "Meta AI", "Siri / Apple Intelligence", "Ollama"]
    ):
        tool = json.loads(json.dumps(base["tools"][0]))
        tool["id"] = f"tool{index}"
        tool["name"] = name
        tools.append(tool)
    base["tools"] = tools
    html = builder.build(base)
    for name in ["ChatGPT", "Gemini", "Claude", "Copilot", "Grok", "Meta AI", "Ollama"]:
        assert name in html
    assert html.count("Company's page") == 8 * 6 * 2
    assert html.count("Checked on December 2, 2026") == 8 * 6 * 2


def test_every_main_view_string_skips_jargon(tmp_path):
    html = builder.build(one_tool(tmp_path))
    outside = builder.text_outside_details(html)
    words = re.findall(r"[A-Za-z0-9']+", outside)
    listed = [word.lower() for word in words]
    assert JARGON.isdisjoint(listed)
    whole = builder.visible_text(html)
    assert "model" in whole.lower()
    assert "model" not in listed


def test_refetch_reports_a_missing_quote_and_does_not_edit(tmp_path):
    data = one_tool(tmp_path)
    path = tmp_path / "sources.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    before = path.read_bytes()
    missing = checker.refetch(data, lambda url: "a page with no matching sentence")
    assert any("quote no longer appears" in line for line in missing)
    assert path.read_bytes() == before
    assert checker.refetch(data, lambda url: "Intro.\nKept for thirty days.\nEnd.\n") == []


def test_html_extractor_skips_script():
    text = checker.html_to_text("<html><p>Hello family.</p><script>token = 1</script></html>")
    assert "Hello family." in text
    assert "token" not in text


def test_shipped_page_and_lessons_link():
    html = (ROOT / "ai-words.html").read_text(encoding="utf-8")
    assert "Here is what each tool says it does with your words, checked on December 2, 2026." in html
    assert "Recheck by March 2, 2027." in html
    assert "DRAFT: NOT FOR PUBLISH" in html
    assert "Spot something out of date? Tell us" in html
    assert "mailto:" not in html
    assert "<script" not in html.lower()
    assert builder.FORBIDDEN.search(builder.visible_text(html)) is None
    outside = builder.text_outside_details(html)
    words = {word.lower() for word in re.findall(r"[A-Za-z0-9']+", outside)}
    assert JARGON.isdisjoint(words)
    lessons = (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")
    assert 'href="ai-words.html"' in lessons
