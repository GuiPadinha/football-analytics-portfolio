"""Pathway: a verified dossier and honest level matching for players outside the data.

The rest of this app evaluates players who are already in StatsBomb/Wyscout open data.
Most of the world's talent is not: a winger in Nairobi, a striker in Kingston, a
goalkeeper in Kathmandu. This module answers the prior question for those players --
how do I become legible to a foreign scout, and where should I realistically aim?

Three rules, same house style as the rest of the app:
  * Every field carries an evidence level. Nothing is labelled verified without a source.
  * Every sentence is rule-generated from the numbers. No rating is invented.
  * Eligibility is stated plainly, including when the answer is "not England, not yet".

The GBE estimate implements Tables 1, 2 and 6 of the FA men's criteria 2026/27
(senior internationals, domestic league minutes, current league band). Continental
minutes and league-finish points (Tables 3-5) are excluded, so the estimate is a
floor, not the FA's decision. Women's criteria are separate and not covered.
"""

from dataclasses import dataclass, field

EVIDENCE_LEVELS = ["self-reported", "coach-confirmed", "match-sheet", "video-timestamped"]
# Documented identity sits above the ladder: age is shown from documents or not at all.
DOCUMENTED = "documented"

RED_FLAGS = [
    "Paying anyone for a trial, a visa letter, or a 'registration fee' -- stop.",
    "An agent who cannot show a FIFA licence number you can check.",
    "A trial invitation with no named club, no dates, and no club email domain.",
    "Pressure to travel on a tourist visa and 'sort the permit later'.",
    "Anyone asking you to state a different age or date of birth.",
]


@dataclass
class PathwayPlayer:
    """A player outside the data. Fictional examples are labelled fictional=True."""

    name: str
    country: str
    position_group: str  # Defender / Midfielder / Forward / Goalkeeper, as in per90.py
    birth_year: int
    club: str
    league_band: int  # FA GBE band 1-6 of the player's current league
    fifa_rank: int  # aggregated FIFA ranking of the player's nation
    minutes: int
    goals: int
    assists: int
    evidence: dict  # field name -> evidence level (see EVIDENCE_LEVELS / DOCUMENTED)
    caps_share: float = 0.0  # share of senior competitive internationals played, 0-1
    minutes_share: float = 0.0  # share of club league minutes played, 0-1
    passport_valid: bool = False
    video_links: list = field(default_factory=list)
    fictional: bool = False

    @property
    def goals_per90(self):
        return round(self.goals * 90 / self.minutes, 2) if self.minutes else 0.0

    @property
    def assists_per90(self):
        return round(self.assists * 90 / self.minutes, 2) if self.minutes else 0.0

    def age_in(self, year):
        return year - self.birth_year


def evidence_summary(player):
    """Count fields by evidence level; self-reported age can never read as verified."""
    counts = {}
    for level in player.evidence.values():
        counts[level] = counts.get(level, 0) + 1
    return counts


def dossier_ready(player):
    """Gate for export: identity documented, minutes at match-sheet level or better,
    and at least one video link. Returns (ready, missing list)."""
    missing = []
    if player.evidence.get("age") != DOCUMENTED:
        missing.append("documented age (birth certificate / passport)")
    if player.evidence.get("minutes") not in ("match-sheet", "video-timestamped"):
        missing.append("minutes backed by match sheets")
    if not player.video_links:
        missing.append("video (3-4 minute cut plus a full-match segment)")
    if not player.passport_valid:
        missing.append("valid passport")
    return (not missing, missing)


# --- FA GBE 2026/27, Tables 1, 2 and 6 (men's criteria, effective 15 June 2026) ---

_AUTO_PASS = [(10, 0.30), (20, 0.40), (30, 0.60), (50, 0.70)]  # rank ceiling -> caps share


def gbe_international_points(fifa_rank, caps_share):
    """Table 1. Returns (points, auto_pass). Outside the top 50 there is no auto
    pass and at most 2 points, however many caps the player has."""
    for ceiling, needed in _AUTO_PASS:
        if fifa_rank <= ceiling:
            if caps_share >= needed:
                return (10, True)
            # Partial points below the auto-pass share, top-50 nations only.
            if caps_share >= 0.60:
                return (10, False)
            if caps_share >= 0.50:
                return (8, False)
            if caps_share >= 0.40:
                return (6, False)
            if caps_share >= 0.30:
                return (4, False)
            if caps_share >= 0.20:
                return (2, False)
            return (0, False)
    if caps_share >= 0.90:
        return (2, False)
    if caps_share >= 0.70:
        return (1, False)
    return (0, False)


def gbe_minutes_points(league_band, minutes_share):
    """Table 2. Below 30% of available league minutes scores nothing, in any band."""
    if minutes_share < 0.30:
        return 0
    # Band 1 at 90-100% is 12; each lower band and each lower share step costs points.
    base = 14 - 2 * league_band  # band1 -> 12, band6 -> 2
    steps_down = 0 if minutes_share >= 0.90 else int((0.90 - minutes_share) / 0.10) + 1
    return max(base - steps_down, 0)


def gbe_league_points(league_band):
    """Table 6: simply being at a club in a banded league."""
    return 14 - 2 * league_band  # band1 -> 12 ... band6 -> 2


def gbe_estimate(player):
    """Floor estimate from Tables 1+2+6. 15 points passes; 10-14 is Exceptions
    Panel territory; ESC places exist for players born in/after 2003 (2026/27)."""
    intl, auto = gbe_international_points(player.fifa_rank, player.caps_share)
    minutes = gbe_minutes_points(player.league_band, player.minutes_share)
    league = gbe_league_points(player.league_band)
    total = intl + minutes + league
    return {
        "international": intl,
        "minutes": minutes,
        "league": league,
        "total": total,
        "auto_pass": auto,
        "passes": auto or total >= 15,
        "exceptions_panel_range": 10 <= total <= 14,
        "esc_age_eligible": player.birth_year >= 2003,
        "note": "Floor estimate: continental and league-finish points (Tables 3-5) excluded.",
    }


def percentile_of(value, pool_values):
    """Where a per-90 number stands in an existing pool, 0-100. The pool is the
    app's own position-group table; the caveat travels with the number."""
    if not pool_values:
        return None
    below = sum(1 for v in pool_values if v < value)
    return round(100 * below / len(pool_values))


def pathway_sentences(player, year=2026):
    """Rule-generated summary, house style: every claim traces to a number above."""
    gbe = gbe_estimate(player)
    ready, missing = dossier_ready(player)
    lines = []
    label = " (fictional example)" if player.fictional else ""
    lines.append(
        f"{player.name}{label}: {player.position_group.lower()}, {player.country}, "
        f"age {player.age_in(year)}, {player.club}. {player.minutes} minutes, "
        f"{player.goals_per90} goals/90, {player.assists_per90} assists/90."
    )
    counts = evidence_summary(player)
    lines.append("Evidence: " + ", ".join(f"{k} x{v}" for k, v in sorted(counts.items())) + ".")
    if player.age_in(year) < 18:
        lines.append(
            "Under 18: FIFA rules generally bar an international transfer for football "
            "before 18. Plan development and documents now; move later."
        )
    if gbe["auto_pass"]:
        lines.append("England GBE: auto pass on senior internationals.")
    elif gbe["passes"]:
        lines.append(f"England GBE estimate: {gbe['total']}/15 -- passes on points (floor estimate).")
    else:
        esc = " ESC-age-eligible, so a club ESC place is the only England route now." \
            if gbe["esc_age_eligible"] else ""
        lines.append(
            f"England GBE estimate: {gbe['total']}/15 -- not viable on points now.{esc} "
            "Aim first at a development league or a stronger continental club, "
            "where minutes raise the score."
        )
    if ready:
        lines.append("Dossier: ready to send.")
    else:
        lines.append("Dossier: not ready. Missing: " + "; ".join(missing) + ".")
    return lines


def sample_players():
    """Two fictional worked examples, proving the module is generic: the same
    code, two unlike starting points, two different honest answers."""
    kenyan_winger = PathwayPlayer(
        name="Example Winger", country="Kenya", position_group="Forward",
        birth_year=2007, club="Example KPL Club", league_band=6, fifa_rank=115,
        minutes=1840, goals=6, assists=5,
        evidence={"age": DOCUMENTED, "minutes": "match-sheet",
                  "goals": "video-timestamped", "assists": "coach-confirmed"},
        caps_share=0.0, minutes_share=0.68, passport_valid=True,
        video_links=["https://example.invalid/highlights"], fictional=True,
    )
    jamaican_striker = PathwayPlayer(
        name="Example Striker", country="Jamaica", position_group="Forward",
        birth_year=2004, club="Example USL Club", league_band=5, fifa_rank=62,
        minutes=2210, goals=11, assists=3,
        evidence={"age": DOCUMENTED, "minutes": "match-sheet",
                  "goals": "video-timestamped", "assists": "match-sheet"},
        caps_share=0.75, minutes_share=0.82, passport_valid=True,
        video_links=["https://example.invalid/highlights",
                     "https://example.invalid/full-match"], fictional=True,
    )
    return [kenyan_winger, jamaican_striker]


def dossier(player, year=2026):
    """Exportable one-page dossier as a plain dict (JSON-ready)."""
    ready, missing = dossier_ready(player)
    return {
        "name": player.name, "fictional_example": player.fictional,
        "country": player.country, "position_group": player.position_group,
        "age": player.age_in(year), "club": player.club,
        "minutes": player.minutes, "goals_per90": player.goals_per90,
        "assists_per90": player.assists_per90,
        "evidence": player.evidence, "video_links": player.video_links,
        "gbe_estimate": gbe_estimate(player),
        "dossier_ready": ready, "missing": missing,
        "summary": pathway_sentences(player, year),
        "red_flags": RED_FLAGS,
    }
