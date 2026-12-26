"""Unit tests for src/pathway.py: evidence gating, GBE Tables 1/2/6, U18 flag,
and the two fictional worked examples (Kenya and Jamaica, same code)."""

from src.pathway import (
    DOCUMENTED, PathwayPlayer, dossier, dossier_ready, gbe_estimate,
    gbe_international_points, gbe_minutes_points, pathway_sentences, percentile_of,
    sample_players,
)


def _player(**overrides):
    base = dict(
        name="Test", country="Kenya", position_group="Forward", birth_year=2007,
        club="Test FC", league_band=6, fifa_rank=115, minutes=1840, goals=6,
        assists=5, evidence={"age": DOCUMENTED, "minutes": "match-sheet"},
        caps_share=0.0, minutes_share=0.68, passport_valid=True,
        video_links=["https://example.invalid/v"],
    )
    base.update(overrides)
    return PathwayPlayer(**base)


def test_outside_top_50_no_auto_pass_and_at_most_two_points():
    assert gbe_international_points(115, 1.0) == (2, False)  # Kenya-rank case
    assert gbe_international_points(51, 0.75) == (1, False)
    assert gbe_international_points(115, 0.5) == (0, False)


def test_auto_pass_thresholds_by_rank():
    assert gbe_international_points(5, 0.30) == (10, True)
    assert gbe_international_points(15, 0.39)[1] is False
    assert gbe_international_points(40, 0.70) == (10, True)


def test_minutes_below_30_percent_scores_nothing_any_band():
    assert gbe_minutes_points(1, 0.29) == 0
    assert gbe_minutes_points(6, 0.95) == 2   # Band 6 full season is worth 2
    assert gbe_minutes_points(1, 0.95) == 12
    assert gbe_minutes_points(5, 0.82) == 3


def test_kenyan_example_gbe_floor_is_low_and_says_so():
    kenyan, _ = sample_players()
    estimate = gbe_estimate(kenyan)
    assert estimate["total"] == 2  # 0 intl + 0 minutes (Band 6) + 2 league
    assert estimate["passes"] is False
    assert estimate["esc_age_eligible"] is True
    text = " ".join(pathway_sentences(kenyan))
    assert "2/15" in text and "not viable" in text


def test_second_region_example_scores_higher_same_code():
    _, jamaican = sample_players()
    assert gbe_estimate(jamaican)["total"] == 8  # 1 + 3 + 4
    assert dossier(jamaican)["dossier_ready"] is True


def test_dossier_gate_blocks_self_reported_age():
    player = _player(evidence={"age": "self-reported", "minutes": "match-sheet"})
    ready, missing = dossier_ready(player)
    assert ready is False
    assert any("documented age" in item for item in missing)


def test_u18_flag_appears():
    text = " ".join(pathway_sentences(_player(birth_year=2009), year=2026))
    assert "Under 18" in text


def test_percentile_of_pool():
    assert percentile_of(0.31, [0.10, 0.20, 0.31, 0.40]) == 50
    assert percentile_of(0.31, []) is None


def test_per90_maths():
    player = _player(minutes=1840, goals=6, assists=5)
    assert player.goals_per90 == 0.29
    assert player.assists_per90 == 0.24
