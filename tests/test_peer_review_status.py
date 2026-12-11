"""Peer review lists must show the status saved on the submission, not the stale log entry."""
import importlib
import sys

import pytest


@pytest.fixture
def prs(tmp_path, monkeypatch):
    monkeypatch.setenv("AUBIE_MNT_1", str(tmp_path))
    sys.modules.pop("peer_review_system", None)
    mod = importlib.import_module("peer_review_system")
    yield mod
    sys.modules.pop("peer_review_system", None)


def test_lists_follow_status_after_enough_reviews(prs):
    system = prs.PeerReviewSystem()
    level = next(iter(prs.DEGREE_REVIEW_REQUIREMENTS))
    need = prs.DEGREE_REVIEW_REQUIREMENTS[level].get("min_reviewers", 1)
    sid = system.submit_capstone("fam-a", "t", "a", "body", level)
    assert [s["submission_id"] for s in system.get_open_submissions("fam-z")] == [sid]

    top = {k: v["max_score"] for k, v in prs.RUBRIC.items()}
    for i in range(need):
        system.submit_review(sid, f"fam-r{i}", "r", top, "good", "accept")

    assert system.get_open_submissions("fam-z") == []
    mine = system.get_family_submissions("fam-a")
    assert [s["status"] for s in mine] == ["accepted"]
    assert mine[0]["avg_score"] == 100.0
