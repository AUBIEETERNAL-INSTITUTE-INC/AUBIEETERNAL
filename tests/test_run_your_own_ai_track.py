"""Run Your Own AI: six DRAFT ONLY Family Co-Learning packs follow the house format and the safety rules."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "lessons" / "run-your-own-ai"
PACKS = sorted(DIR.glob("lesson-0[1-6]-*.md"))
BANNED = re.compile(r"(?i)\b(school|class(es|room)?|teachers?|degrees?|grades?|students?|colleges?|universit(y|ies))\b")


def test_six_packs_in_order_plus_overview():
    assert [p.name.split("-")[1] for p in PACKS] == ["01", "02", "03", "04", "05", "06"]
    assert (DIR / "00-track-overview.md").is_file()
    for n, p in enumerate(PACKS, 1):
        assert f"**Sequence:** Run Your Own AI (Lesson {n} of 6)" in p.read_text(encoding="utf-8")


def test_packs_follow_the_house_format():
    for p in PACKS:
        t = p.read_text(encoding="utf-8")
        for need in ("**Status:** DRAFT ONLY", "**Who it's for:** Families learning together", "**Suggested XP:** 30",
                     "## Family Co-Learning Flow", "### 3. Reflection question", "### 4. Practical family activity",
                     "### Learning goals", "### Answer key", "### Check for understanding (3 questions)",
                     "### Steelman for and against", "## Sources"):
            assert need in t, (p.name, need)
        assert '[VER' + 'IFY]' not in t, (p.name, 'review marker left')
        assert len(re.findall(r"(?m)^1\. .*\n2\. .*\n3\. ", t.split("### Check for understanding")[1])) == 1, p.name


def test_track_files_are_english_draft_only_and_not_startos():
    for p in [*PACKS, DIR / "00-track-overview.md"]:
        t = p.read_text(encoding="utf-8")
        assert "DRAFT ONLY" in t, p.name
        assert "startos" not in t.lower() and "start os" not in t.lower(), p.name
        assert not re.search(r"[áéíóúñ¿¡]", t), f"{p.name}: no Spanish in the English draft"
        assert not BANNED.search(t), (p.name, BANNED.search(t).group(0))
        assert not re.search(r"(?i)https?://|\b(?!127\.0\.0\.1)\d{1,3}(\.\d{1,3}){3}\b|ts\.net|tailscale|/home/|/mnt/|vanhorn|m systems|sudo|ssh ", t), p.name


def test_lesson_3_teaches_only_safe_commands():
    t = (DIR / "lesson-03-starting-a-local-model.md").read_text(encoding="utf-8")
    for cmd in ("ollama list", "ollama run qwen2.5:7b", "ollama ps", "ollama stop qwen2.5:7b"):
        assert f"`{cmd}`" in t, cmd
    assert "`ollama rm`" in t and "Do not run `ollama rm`" in t
    assert not re.search(r"`ollama (pull|rm|signin|serve|create|push)[^`]*`", t.replace("`ollama rm`", "")), "only list/run/ps/stop are taught"
    assert "curl " not in t and "| sh" not in t


def test_worked_arithmetic_matches_the_packs():
    # Lesson 2: bits per parameter from real file sizes and parameter counts.
    assert round(4.7 * 8 / 7.62, 1) == 4.9 and round(9.0 * 8 / 14.8, 1) == 4.9
    assert round(1000 * 4.9 / 8) == 612 and round(612 / 12) == 51 and round(600 / 12) == 50 and round(612 / 61) == 10
    l2 = (DIR / "lesson-02-what-fits-on-a-home-computer.md").read_text(encoding="utf-8")
    assert "4.7 GB × 8 ÷ 7.62 billion = about **4.9 bits**" in l2 and "9.0 GB × 8 ÷ 14.8 billion = about **4.9 bits**" in l2
    # Lesson 4: the sums printed in the pack.
    assert 47 + 38 == 85 and 40 + 30 == 70 and 7 + 8 == 15 and 70 + 15 == 85
    # Lesson 6: kilowatt-hours and cost.
    assert 170 / 1000 == 0.17 and round(0.17 * 0.15, 4) == 0.0255 and round(0.17 * 2 * 0.15, 3) == 0.051
    assert round(0.17 * 3 * 0.20, 3) == 0.102
    l6 = (DIR / "lesson-06-limits-cost-and-when-to-stop.md").read_text(encoding="utf-8")
    for s in ("0.17 × $0.15 = $0.0255", "**170 watts**", "(8.84 W)", "= $0.051, about 5 cents", "= $0.102, about 10 cents"):
        assert s in l6, s
