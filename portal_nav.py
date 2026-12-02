"""portal_nav.py: the friendlier, grouped sidebar for the Institute portal (campus prototype).

Today the sidebar shows 7 family groups with 32 buttons (30 different pages; Flash Cards and Parent Guide
appear twice), and Admin view adds 37 more under "Behind the scenes". This module regroups the SAME pages
into six plain groups (Home, Learn, Play, Progress, Family, Help) and gives a few pages friendlier labels.

Nothing is removed: every page name app.py knows keeps its route, so ?tab= links and old buttons still work.
Any page this table does not know about lands in "More" at run time, so a new page can never vanish.

Feature flag: AUBIE_PORTAL_GROUPED_NAV. ON by default (Matthew, 2026-11-29); "0"/"false"/"off"/"no" turns it off.
DEFAULT_ON is the one-line switch.
Pure data and pure functions: no file, network or process access.
"""
from __future__ import annotations

import os

FLAG_ENV = "AUBIE_PORTAL_GROUPED_NAV"
DEFAULT_ON = True

# New page added by the campus prototype (rendered by campus_ui.py when the flag is on).
CAMPUS_TAB = "🧭 Campus Map"
MORE_GROUP = "➕ More"

# group label -> page entries, in the order learners see them. Entries are the exact strings app.py uses
# (emoji + route name), so the route a button opens is unchanged.
GROUPS: dict[str, list[str]] = {
    "🏠 Home": [
        "🌍 Welcome",
        CAMPUS_TAB,
        "🔮 Oracle",
        "📊 Dashboard",
        "🌅 Digest",
    ],
    "📚 Learn": [
        "📖 Lesson Library",
        "🏫 School",
        "🗺️ Curriculum Map",
        "👧 Kid Curriculum",
        "📚 Taleb Curriculum",
        "🥽 Family Co-Learning",
        "🃏 Flash Cards",
        "🏛️ Learning Pathway",
        "📚 Grokipedia",
    ],
    "🎮 Play": [
        "🌊 Cash Flow Quest",
        "🎲 Family Games",
        "🍋 Lemonade Stand",
        "🎮 Daily Quests",
        "🦅 Sovereign Life",
        "💰 Sovereign Cashflow",
        "🔧 Sovereign Builder",
    ],
    "🏅 Progress": [
        "📜 Learning Records",
        "📈 Parent Dashboard",
    ],
    "👨‍👩‍👧 Family": [
        "🧬 Family Lattice",
        "👵 Grandparent Wisdom",
        "👑 Family Dynasty",
        "🏫 Community Mode",
    ],
    "🧭 Help": [
        "👨‍👩‍👧 Parent Guide",
        "🛡️ Child Privacy",
        "📥 Submit Curriculum",
    ],
}

# Friendlier button text. The route (text after the first space of the entry) never changes.
LABELS: dict[str, str] = {
    "🔮 Oracle": "💬 Ask Aubie",
    "🏫 School": "🏛️ Lesson Hub",
    "🗺️ Curriculum Map": "🗺️ Learning Map",
    "👧 Kid Curriculum": "👧 Young Learner Lessons",
    "📚 Taleb Curriculum": "📚 Taleb Lessons",
    "🥽 Family Co-Learning": "🥽 Learn Together",
    "📈 Parent Dashboard": "📈 Family Progress",
    "👨‍👩‍👧 Parent Guide": "🆘 Help & Family Guide",
    "🛡️ Child Privacy": "🛡️ Privacy & Safety",
    "📥 Submit Curriculum": "📥 Suggest a Lesson",
    "🏫 Community Mode": "🏘️ Community Mode",
}

# Grown-up only: messaging between families (Nostr). These live in "Behind the scenes" (Admin view) and are
# never placed in a family group, even if an older family dict still lists them. app.py also blocks the routes
# (including ?tab= links) unless Admin view is on.
GROWNUP_ONLY = ("💬 Family Messaging", "👥 Family Groups")
GROWNUP_ONLY_ROUTES = ("Family Messaging", "Family Groups", "Family Messages")
BLOCKED_ROUTE = "__grown_up_only__"

# Pages reachable today only through a ?tab= link (no sidebar button). Kept here so the plan and tests see them.
DEEP_LINK_ONLY = ("Family Messages", "Lattice Feed", "Legal HUD", "Swarm Evolution")


def grouped_nav_enabled(environ: dict | None = None) -> bool:
    raw = (os.environ if environ is None else environ).get(FLAG_ENV)
    if raw is None or not raw.strip():
        return DEFAULT_ON
    return raw.strip().lower() not in {"0", "false", "off", "no"}


def route_name(entry: str) -> str:
    """'🏫 School' -> 'School' (the same split app.py uses for active_tab)."""
    return entry.split(" ", 1)[1] if " " in entry else entry


def grownup_only(active: str) -> bool:
    """True when the active page is a grown-up-only messaging page (same substring match app.py routes use)."""
    return any(r in (active or "") for r in GROWNUP_ONLY_ROUTES)


MAX_UNLOCK_TRIES = 5


def try_unlock_admin(session, code: str, verify) -> bool:
    """Turn on Admin view for this session only if `verify(code)` accepts a grown-up passcode.
    After MAX_UNLOCK_TRIES wrong tries the session stays locked. Nothing is written to disk."""
    tries = int(session.get("admin_unlock_tries", 0) or 0)
    if tries >= MAX_UNLOCK_TRIES:
        return False
    if code and verify(code):
        session["admin_view"] = True
        session["admin_unlock_tries"] = 0
        return True
    session["admin_unlock_tries"] = tries + 1
    return False


def friendly_label(entry: str) -> str:
    return LABELS.get(entry, entry)


def grouped_categories(family: dict[str, list[str]], behind: dict[str, list[str]] | None = None) -> dict[str, list[str]]:
    """Regroup the live sidebar dicts. Every entry in `family` and `behind` appears exactly once in the result."""
    live = []
    for tabs in family.values():
        for t in tabs:
            if t not in live and t not in GROWNUP_ONLY:
                live.append(t)
    behind_entries = {t for tabs in (behind or {}).values() for t in tabs}
    out: dict[str, list[str]] = {}
    placed: set[str] = set()
    for group, tabs in GROUPS.items():
        keep = [t for t in tabs if (t in live or t == CAMPUS_TAB) and t not in placed]
        placed.update(keep)
        if keep:
            out[group] = keep
    leftovers = [t for t in live if t not in placed and t not in behind_entries]
    if leftovers:
        out[MORE_GROUP] = leftovers
        placed.update(leftovers)
    for group, tabs in (behind or {}).items():
        out[group] = [t for t in tabs if t not in placed]
    return out
