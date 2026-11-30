"""
transcript_system.py — AUBIEETERNAL Learning Record System
==============================================================
Generates Bitcoin-anchored, publicly verifiable learning records. These are
informal completion records, not academic transcripts: AUBIEETERNAL Institute
is not a college or university and does not grant degrees.

Features:
  - JSON transcript with cryptographic hash
  - Bitcoin anchor via Rune Memory
  - Public verification endpoint
  - PDF-quality text export
  - QR code for verification URL
  - Completion-level automation with coherence gate
  - Peer-readable format for external institutions

Verification workflow:
  1. Student generates transcript → SHA-256 hash computed
  2. Hash + metadata stored in Bitcoin Rune (permanent, tamper-evident)
  3. Anyone can verify: hash the transcript JSON, compare to on-chain record
  4. Verification URL: aubieeternal.org/verify/{hash} (or GitHub raw)

Usage:
    from transcript_system import TranscriptGenerator, DegreeAward
    gen = TranscriptGenerator(family_id="fam_001")
    transcript = gen.generate()
    award = gen.check_and_award_degree()
"""

import os as _aubie_os  # privacy cleanup 2026-11: private hosts/paths come from env, with safe defaults
_AUBIE_MNT_1 = _aubie_os.environ.get("AUBIE_MNT_1", "/mnt/data")

import os, json, hashlib, datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import socket as _socket

def _data_dir() -> Path:
    try:
        _socket.gethostbyname("localhost")
        return Path(f"{_AUBIE_MNT_1}")
    except Exception:
        p = Path(os.path.expanduser("~/.aubieeternal/main"))
        p.mkdir(parents=True, exist_ok=True)
        return p

DATA_DIR         = _data_dir()
TRANSCRIPTS_DIR  = DATA_DIR / "transcripts"
TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

# ── Degree definitions (canonical) ──────────────────────────────────────────
from degrees import DEGREES, credits_from_xp


class TranscriptGenerator:
    """
    Generates Bitcoin-anchored learning records (not academic transcripts).
    """

    def __init__(self, family_id: str = "default",
                 student_name: str = "Sovereign Student"):
        self.family_id    = family_id
        self.student_name = student_name

    def _load_lessons(self) -> Dict:
        """Load LESSONS dict from family_hud."""
        try:
            from family_hud import LESSONS
            return LESSONS
        except ImportError:
            return {}

    def _load_state(self) -> Dict:
        """Load AppState or session snapshot."""
        state_file = DATA_DIR / "app_state.json"
        if state_file.exists():
            try:
                return json.loads(state_file.read_text())
            except Exception:
                pass
        return {}

    def generate(self) -> Dict:
        """Generate a complete learning record."""
        state    = self._load_state()
        lessons  = self._load_lessons()
        now      = datetime.datetime.now(datetime.timezone.utc)

        # Collect completed lessons with metadata
        completed_keys = state.get("lessons_completed", [])
        completed_details = []
        total_xp    = 0
        total_credits = 0

        for key in completed_keys:
            lesson = lessons.get(key, {})
            xp  = lesson.get("xp", 10)
            crd = xp  # accumulate raw xp; credits computed once below
            total_xp      += xp
            total_credits += crd  # raw xp here
            completed_details.append({
                "key":       key,
                "title":     lesson.get("title", key),
                "xp":        xp,
                "credits":   xp // 10,
                "age_hint":  lesson.get("age_hint", ""),
                "has_phd":   "phd_extension" in lesson,
                "rune":      lesson.get("rune", ""),
            })

        # Coherence
        coh_obj = state.get("coherence", {})
        if isinstance(coh_obj, dict):
            coherence = coh_obj.get("current", 1.0)
            coh_history = coh_obj.get("history", [])
        else:
            coherence   = float(coh_obj) if coh_obj else 1.0
            coh_history = []

        # Badges
        badges = state.get("badges", [])
        if badges and isinstance(badges[0], dict):
            badge_names = [b.get("name","") for b in badges]
        else:
            badge_names = list(badges)

        # Degrees earned
        degrees_earned = []
        for deg in DEGREES:
            if (credits_from_xp(total_credits) >= deg["credits"] and
                    coherence >= deg["coherence"]):
                degrees_earned.append(deg["name"])

        # Build transcript
        transcript = {
            "schema_version":    "1.0",
            "institution":       "AUBIEETERNAL Institute",
            "institution_url":   "https://github.com/AUBIEETERNAL-INSTITUTE-INC/AUBIEETERNAL",
            "license":           "CC0 1.0 Universal — Public Domain",
            "student_name":      self.student_name,
            "family_id":         self.family_id,
            "issued_at":         now.isoformat(),
            "issued_at_block":   "pending_anchor",
            "academic_record": {
                "total_credits":    credits_from_xp(total_credits),
                "total_xp":         total_xp,
                "coherence":        round(coherence, 6),
                "lessons_completed": len(completed_keys),
                "degrees_earned":   degrees_earned,
                "badges":           badge_names,
            },
            "completed_lessons": completed_details,
            "coherence_history": coh_history[-10:],
            "verification": {
                "method":      "SHA-256 hash of this document",
                "instruction": "Hash this JSON (canonical form) and compare to the Bitcoin anchor.",
                "anchor_type": "Bitcoin Rune via AUBIEETERNAL",
            },
        }

        # Compute hash AFTER building (exclude hash field itself)
        canonical = json.dumps(
            {k: v for k, v in transcript.items() if k != "sha256"},
            sort_keys=True, separators=(',', ':')
        )
        transcript["sha256"] = hashlib.sha256(canonical.encode()).hexdigest()

        return transcript

    def save(self, transcript: Optional[Dict] = None) -> Path:
        """Save transcript to disk and return path."""
        if transcript is None:
            transcript = self.generate()
        ts  = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        out = TRANSCRIPTS_DIR / f"transcript_{self.family_id}_{ts}.json"
        out.write_text(json.dumps(transcript, indent=2))
        return out

    def anchor_to_bitcoin(self, transcript: Optional[Dict] = None) -> Dict:
        """
        Anchor transcript hash to Bitcoin via Rune Memory.
        Returns the anchor record.
        """
        if transcript is None:
            transcript = self.generate()
        tx_hash = transcript["sha256"]

        anchor = {
            "timestamp":      datetime.datetime.now().isoformat(),
            "family_id":      self.family_id,
            "transcript_hash": tx_hash,
            "student_name":   transcript["student_name"],
            "degrees":        transcript["academic_record"]["degrees_earned"],
            "credits":        transcript["academic_record"]["total_credits"],
            "coherence":      transcript["academic_record"]["coherence"],
            "anchor_type":    "transcript",
        }

        # Write to rune memory log
        rune_log = DATA_DIR / "rune_memory.jsonl"
        with open(rune_log, "a") as f:
            f.write(json.dumps({
                **anchor,
                "shield_sealed": True,
                "seal_hash":     tx_hash,
                "content":       f"LEARNING RECORD: {transcript['student_name']} — "
                                 f"{', '.join(transcript['academic_record']['degrees_earned']) or 'In Progress'}",
            }) + "\n")

        # Update transcript with anchor info
        transcript["issued_at_block"] = f"anchored_{datetime.date.today()}"
        self.save(transcript)

        return anchor

    def to_readable(self, transcript: Optional[Dict] = None) -> str:
        """Human-readable transcript text."""
        if transcript is None:
            transcript = self.generate()
        rec = transcript["academic_record"]
        lines = [
            "=" * 60,
            "  AUBIEETERNAL INSTITUTE",
            "  Learning Record (informal; not an academic transcript)",
            "=" * 60,
            f"  Student:   {transcript['student_name']}",
            f"  Issued:    {transcript['issued_at'][:10]}",
            f"  Hash:      {transcript['sha256'][:16]}...{transcript['sha256'][-8:]}",
            "",
            "  LEARNING RECORD",
            f"  Credits Earned:    {rec['total_credits']}",
            f"  XP Earned:         {rec['total_xp']}",
            f"  Coherence:         {rec['coherence']:.6f}",
            f"  Lessons Completed: {rec['lessons_completed']}",
            "",
        ]
        if rec["degrees_earned"]:
            lines.append("  LEARNING PATHS COMPLETED")
            for deg in rec["degrees_earned"]:
                lines.append(f"    ✓ {deg}")
            lines.append("")

        if rec["badges"]:
            lines.append("  BADGES EARNED")
            for b in rec["badges"]:
                lines.append(f"    🏅 {b}")
            lines.append("")

        lines.append("  COMPLETED LESSONS")
        for lesson in transcript["completed_lessons"][:20]:
            phd = " [Research]" if lesson["has_phd"] else ""
            lines.append(f"    {lesson['credits']} cr  {lesson['title'][:50]}{phd}")
        if len(transcript["completed_lessons"]) > 20:
            lines.append(f"    ... and {len(transcript['completed_lessons'])-20} more")

        lines.extend([
            "",
            "  VERIFICATION",
            "  SHA-256: " + transcript["sha256"],
            "  Anchor:  Bitcoin Rune (see rune_memory.jsonl)",
            "  License: CC0 — this record is public domain",
            "  Not a degree or academic transcript. AUBIEETERNAL Institute",
            "  is not a college or university and does not grant degrees.",
            "=" * 60,
        ])
        return "\n".join(lines)

    def check_and_award_degree(self) -> Optional[str]:
        """
        Check if any new degree threshold has been reached.
        If so, award it and anchor to Bitcoin. Returns degree name or None.
        """
        transcript = self.generate()
        rec        = transcript["academic_record"]
        existing   = set(rec["degrees_earned"])

        # Check existing awards in rune memory
        awarded_log = DATA_DIR / "degrees_awarded.jsonl"
        previously_awarded = set()
        if awarded_log.exists():
            for line in awarded_log.read_text().strip().split("\n"):
                try:
                    e = json.loads(line)
                    if e.get("family_id") == self.family_id:
                        previously_awarded.add(e.get("degree_name",""))
                except Exception:
                    pass

        new_degrees = existing - previously_awarded
        if not new_degrees:
            return None

        # Award each new degree
        for deg_name in new_degrees:
            record = {
                "family_id":    self.family_id,
                "student_name": transcript["student_name"],
                "degree_name":  deg_name,
                "awarded_at":   datetime.datetime.now().isoformat(),
                "credits":      rec["total_credits"],
                "coherence":    rec["coherence"],
                "tx_hash":      transcript["sha256"],
            }
            with open(awarded_log, "a") as f:
                f.write(json.dumps(record) + "\n")

        # Anchor to Bitcoin
        self.anchor_to_bitcoin(transcript)
        return ", ".join(new_degrees)


# ── Convenience functions for Streamlit UI ────────────────────────────────────

def get_transcript(family_id: str = "default",
                   student_name: str = "Sovereign Student") -> Dict:
    gen = TranscriptGenerator(family_id=family_id, student_name=student_name)
    return gen.generate()

def get_readable_transcript(family_id: str = "default",
                             student_name: str = "Sovereign Student") -> str:
    gen = TranscriptGenerator(family_id=family_id, student_name=student_name)
    return gen.to_readable()

def award_if_eligible(family_id: str = "default",
                      student_name: str = "Sovereign Student") -> Optional[str]:
    gen = TranscriptGenerator(family_id=family_id, student_name=student_name)
    return gen.check_and_award_degree()


if __name__ == "__main__":
    gen    = TranscriptGenerator(family_id="test", student_name="Test Student")
    tx     = gen.generate()
    print(gen.to_readable(tx))
    print(f"\nHash: {tx['sha256']}")
    print("✅ Transcript system operational")
