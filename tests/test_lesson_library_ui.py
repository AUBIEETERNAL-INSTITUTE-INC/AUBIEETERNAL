"""The Lesson Library page, run headless with Streamlit's AppTest. The model is never called: it is replaced by a tripwire."""

import pytest
from streamlit.testing.v1 import AppTest

import lesson_library as ll
import lesson_tutor as lt


def _page():
    import lesson_library_ui
    lesson_library_ui.render("Lesson Library")


@pytest.fixture(autouse=True)
def tripwire_and_private_paths(monkeypatch, tmp_path):
    def boom(*a, **k):
        raise AssertionError("the model was called from a UI test")
    monkeypatch.setattr(lt, "ollama_chat", boom)
    monkeypatch.setattr(lt, "LOG_FILE", tmp_path / "q.jsonl")
    monkeypatch.setattr(lt, "HOT_FILE", tmp_path / "nohot")


def _text(at):
    parts = [e.value for e in at.markdown] + [e.value for e in at.caption] + [e.value for e in at.subheader] + [e.value for e in at.header]
    return "\n".join(parts)


def _run():
    at = AppTest.from_function(_page, default_timeout=30).run()
    assert not at.exception, at.exception
    return at


def test_list_shows_the_library_lessons_grouped_with_filters_and_the_education_note():
    at = _run()
    text = _text(at)
    assert "Lesson Library" in text and "What is Money" in text and "education, not financial advice" in text
    assert [b.label for b in at.button] == ["Family progress"] + ["Open lesson"] * len(ll.library())   # every listed lesson, including the 3 Math Hall lessons
    radios = {r.label: list(r.options) for r in at.radio}
    assert radios["Show lessons for"] == ["All", "Younger learners", "Older stretch notes"]
    assert radios["Tracks"][0] == "All" and "What is Money" in radios["Tracks"]
    for label in ("Lesson 1:", "Lesson 2:", "Lesson 3:", "Lesson 4:", "Lesson 5:", "Lesson 6:"):
        assert label in text
    assert "Math Hall" in text and "Lesson 3: Fair Shares" in text and "aubieeternal-institute.org" in text


def test_a_lesson_page_has_the_video_the_reading_and_the_tutor_box_with_its_notes():
    at = _run()
    at.button(key="ll_open_what-is-money-01").click().run()
    assert not at.exception, at.exception
    text = _text(at)
    assert "Ask the tutor" in text and "This tutor can only help with this lesson." in text
    assert "education, not financial advice" in text and "not a person" in text and "not for emergencies" in text
    assert "don't type names" in text
    labels = [e.label for e in at.expander]
    assert "Read: for younger learners" in labels and "Read: for the grown-up guide" in labels
    assert at.text_area(key="ll_q_what-is-money-01").max_chars == lt.MAX_CHARS
    assert any(b.label == "Ask" for b in at.button) and any(b.label.endswith("All lessons") for b in at.button)
    assert len(at.get("video")) == 1


def test_off_topic_and_advice_and_crisis_questions_are_handled_in_the_page_without_the_model():
    at = _run()
    at.button(key="ll_open_what-is-money-01").click().run()
    ask = next(b for b in at.button if b.label == "Ask")
    for question, expected, kind in (("What's the best video game?", lt.MSG_OFF_TOPIC, "info"), ("Should I buy this coin?", lt.MSG_ADVICE, "info"),
                                     ("I want to hurt myself", lt.MSG_CRISIS, "warning")):
        at.text_area(key="ll_q_what-is-money-01").set_value(question)
        next(b for b in at.button if b.label == "Ask").click().run()
        assert not at.exception, at.exception
        shown = [e.value for e in getattr(at, kind)]
        assert expected in shown, (question, shown)


def test_the_back_button_returns_to_the_list():
    at = _run()
    at.button(key="ll_open_what-is-money-04").click().run()
    at.button(key="ll_back").click().run()
    assert [b.label for b in at.button] == ["Family progress"] + ["Open lesson"] * len(ll.library())   # every listed lesson, including the 3 Math Hall lessons
