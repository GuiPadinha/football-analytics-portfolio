"""Unit tests for src/similarity.py: league normalisation, percentiles, clustering, and the
lookalike and pair-closeness lookups."""

import numpy as np
import pandas as pd
import pytest

from src.per90 import (
    GK_PER90_FEATURE_COLUMNS, PER90_FEATURE_COLUMNS,
)
from src.similarity import (
    compute_silhouette_scores, feature_columns_for, find_similar_players, goodness_percentiles,
    league_adjusted_percentiles, normalize_within_competition, pair_closeness, rank_matches,
    PER90_LEAGUE_Z_COLUMNS,
)


def _player_pool():
    # Two position groups so the "restricted to own group" behaviour is actually
    # exercised: a defender pool (all near each other) and one lone forward who
    # would otherwise look "similar" by raw distance if groups weren't respected.
    return pd.DataFrame([
        {"player": "Target", "team": "T", "position_group": "Defender", "f1": 0.0, "f2": 0.0},
        {"player": "Near", "team": "T", "position_group": "Defender", "f1": 0.1, "f2": 0.1},
        {"player": "Far", "team": "T", "position_group": "Defender", "f1": 5.0, "f2": 5.0},
        {"player": "WrongGroup", "team": "T", "position_group": "Forward", "f1": 0.05, "f2": 0.05},
    ])


def test_find_similar_players_excludes_self_and_restricts_to_position_group():
    result = find_similar_players(_player_pool(), ["f1", "f2"], player="Target", team="T", n=5)

    assert "Target" not in result["player"].values          # never recommends the player to themselves
    assert "WrongGroup" not in result["player"].values       # different position_group, excluded even though closer
    assert list(result["player"]) == ["Near", "Far"]         # ranked nearest-first within the group


def test_find_similar_players_respects_n():
    result = find_similar_players(_player_pool(), ["f1", "f2"], player="Target", team="T", n=1)
    assert len(result) == 1
    assert result.iloc[0]["player"] == "Near"


def test_find_similar_players_raises_for_unknown_player():
    with pytest.raises(ValueError):
        find_similar_players(_player_pool(), ["f1", "f2"], player="Nobody", team="T")


def test_find_similar_players_includes_competition_column_when_present():
    pool = _player_pool()
    pool["competition"] = ["Comp A", "Comp A", "Comp A", "Comp B"]
    result = find_similar_players(pool, ["f1", "f2"], player="Target", team="T", n=5)
    assert "competition" in result.columns
    assert result.set_index("player").loc["Near", "competition"] == "Comp A"


def test_find_similar_players_omits_competition_column_when_absent():
    # Single-dataset callers (notebooks/pipeline) carry no competition column at all -
    # must not KeyError trying to keep a column that was never there.
    result = find_similar_players(_player_pool(), ["f1", "f2"], player="Target", team="T", n=5)
    assert "competition" not in result.columns


def test_normalize_within_competition_z_scores_relative_to_own_league():
    # Two leagues with very different baselines: League A's players cluster around a rate of
    # 10, League B's around 100 — a raw comparison would say every League B player "presses
    # more" than every League A player, purely from the league-level baseline, not style. After
    # league normalisation, a player's z-score should reflect standing *within their own
    # league* only, so the "high" League A player and the "high" League B player land at the
    # same relative position.
    features = pd.DataFrame({
        "competition": ["A", "A", "A", "B", "B", "B"],
        "pressures_p90": [8.0, 10.0, 12.0, 80.0, 100.0, 120.0],
    })
    z = normalize_within_competition(features, ["pressures_p90"])

    assert list(z.columns) == ["pressures_p90_lz"]
    # Same relative position (highest in a 3-player group, symmetric spacing) -> identical
    # z-score regardless of the two leagues' very different raw baselines (10 vs 100).
    assert z.loc[2, "pressures_p90_lz"] == pytest.approx(z.loc[5, "pressures_p90_lz"])
    assert z.loc[0, "pressures_p90_lz"] == pytest.approx(z.loc[3, "pressures_p90_lz"])
    # Each league's own z-scores are mean 0 (a raw pooled z-score would not be, since League B's
    # mean is ~10x League A's).
    assert z.loc[[0, 1, 2], "pressures_p90_lz"].mean() == pytest.approx(0.0, abs=1e-9)
    assert z.loc[[3, 4, 5], "pressures_p90_lz"].mean() == pytest.approx(0.0, abs=1e-9)


def test_normalize_within_competition_fills_zero_for_degenerate_groups():
    # A competition with a single player (std is undefined, 0/0) and one with zero variance
    # (every player identical on this stat) both produce a NaN z-score before the guard - "no
    # relative signal available" is filled with 0.0 (neutral) rather than propagating NaN into
    # clustering/distance, which would silently corrupt every downstream computation touching
    # that player.
    features = pd.DataFrame({
        "competition": ["Solo", "Tied", "Tied"],
        "tackles_p90": [5.0, 3.0, 3.0],
    })
    z = normalize_within_competition(features, ["tackles_p90"])

    assert (z["tackles_p90_lz"] == 0.0).all()
    assert z["tackles_p90_lz"].notna().all()


def test_normalize_within_competition_groups_by_position_group_too_when_asked():
    # Called with an extra group column (e.g. position_group), normalisation happens within
    # each (competition, position_group) pair independently - a defender's rate is never
    # compared to a forward's when computing the league baseline.
    features = pd.DataFrame({
        "competition": ["A", "A", "A", "A"],
        "position_group": ["Defender", "Defender", "Forward", "Forward"],
        "shots_p90": [1.0, 3.0, 10.0, 30.0],
    })
    z = normalize_within_competition(features, ["shots_p90"], group_columns=("competition", "position_group"))

    # Defenders (1.0, 3.0) and forwards (10.0, 30.0) are each their own 2-player group -> the
    # lower player in each group gets the same (negative) z-score, unaffected by the other
    # group's much larger raw values.
    assert z.loc[0, "shots_p90_lz"] == pytest.approx(z.loc[2, "shots_p90_lz"])
    assert z.loc[1, "shots_p90_lz"] == pytest.approx(z.loc[3, "shots_p90_lz"])


def test_compute_silhouette_scores_prefers_true_cluster_count():
    # Two tight, well-separated blobs: the silhouette score should peak at K=2,
    # the real cluster count — the property that lets it recommend a K where the
    # always-decreasing elbow inertia cannot.
    rng = np.random.default_rng(0)
    X = pd.DataFrame(
        np.vstack([rng.normal(0.0, 0.1, size=(30, 2)), rng.normal(5.0, 0.1, size=(30, 2))]),
        columns=["f1", "f2"],
    )
    scores = compute_silhouette_scores(X, k_range=range(2, 6))

    assert scores.idxmax() == 2
    assert scores.loc[2] > 0.8       # near-perfect separation scores close to 1


def test_goodness_percentiles_flips_lower_is_better_stats_on_a_series():
    # A goalkeeper at the 90th raw percentile of goals_conceded_p90 concedes more than 90% of
    # peers — the worst outcome, not the best — so the goodness-adjusted value should read as
    # the 10th percentile instead. tackles_p90 (more is better) must be left untouched.
    raw = pd.Series({"goals_conceded_p90": 0.9, "tackles_p90": 0.9})
    adjusted = goodness_percentiles(raw)

    assert adjusted["goals_conceded_p90"] == pytest.approx(0.1)
    assert adjusted["tackles_p90"] == pytest.approx(0.9)


def test_goodness_percentiles_flips_lower_is_better_stats_on_a_dataframe():
    # Same flip, applied column-wise across a whole pool's rank(pct=True) output.
    raw = pd.DataFrame({
        "goals_conceded_p90": [0.2, 0.8],
        "saves_p90": [0.2, 0.8],
    })
    adjusted = goodness_percentiles(raw)

    assert adjusted["goals_conceded_p90"].tolist() == pytest.approx([0.8, 0.2])
    assert adjusted["saves_p90"].tolist() == pytest.approx([0.2, 0.8])


def test_goodness_percentiles_does_not_mutate_input():
    raw = pd.Series({"goals_conceded_p90": 0.9})
    goodness_percentiles(raw)

    assert raw["goals_conceded_p90"] == pytest.approx(0.9)


def test_rank_matches_returns_the_whole_group_nearest_first():
    ranked = rank_matches(_player_pool(), ["f1", "f2"], player="Target", team="T")
    assert list(ranked["player"]) == ["Near", "Far"]
    assert ranked["distance"].is_monotonic_increasing
    everyone = rank_matches(_player_pool(), ["f1", "f2"], player="Target", team="T", within_position_group=False)
    assert list(everyone["player"]) == ["WrongGroup", "Near", "Far"]


def _lz_pool(**columns):
    features = pd.DataFrame({"competition": ["A", "A", "A", "B", "B", "B"], **columns})
    return features.join(normalize_within_competition(features, list(columns)))


def test_league_adjusted_percentiles_rank_standing_within_the_league_not_the_raw_rate():
    pool = _lz_pool(pressures_p90=[8.0, 10.0, 12.0, 80.0, 100.0, 105.0])
    pct = league_adjusted_percentiles(pool, ["pressures_p90"])
    assert pct.loc[2, "pressures_p90"] == 1.0                     # 12 tops its league by the most...
    assert pool["pressures_p90"].rank(pct=True)[2] == pytest.approx(0.5)  # ...and is 3rd of 6 raw


def test_league_adjusted_percentiles_give_the_best_on_a_lower_is_better_stat_a_full_one():
    pool = _lz_pool(goals_conceded_p90=[1.0, 1.5, 2.0, 0.8, 1.2, 2.0])
    pct = league_adjusted_percentiles(pool, ["goals_conceded_p90"])
    assert pct.loc[0, "goals_conceded_p90"] == 1.0                # fewest relative to its league
    assert pct.loc[5, "goals_conceded_p90"] == pytest.approx(1 / 6)


def test_league_adjusted_percentiles_add_save_pct_only_when_the_group_has_it():
    keepers = _lz_pool(saves_p90=[2.0, 3.0, 4.0, 2.0, 3.0, 4.0]).assign(
        save_pct=[0.60, 0.70, 0.80, 0.70, 0.71, 0.78]
    )
    pct = league_adjusted_percentiles(keepers, ["saves_p90"])
    assert list(pct.columns) == ["saves_p90", "save_pct"]
    assert pct["save_pct"].idxmax() == 5                          # 0.78 stands further above its league than 0.80
    outfield = _lz_pool(shots_p90=[1.0, 2.0, 3.0, 1.0, 2.0, 3.0]).assign(save_pct=np.nan)
    assert list(league_adjusted_percentiles(outfield, ["shots_p90"]).columns) == ["shots_p90"]


def _app_pool():
    """A small pool shaped like app_data's: three outfield groups and keepers, two games, the real
    stat columns, and `_lz` z-scored within competition and position group as app_data does."""
    rng = np.random.default_rng(0)
    rows = []
    for gender, competition in (("male", "M"), ("female", "W")):
        for group, columns, size in (("Defender", PER90_FEATURE_COLUMNS, 8), ("Midfielder", PER90_FEATURE_COLUMNS, 8),
                                     ("Forward", PER90_FEATURE_COLUMNS, 8), ("Goalkeeper", GK_PER90_FEATURE_COLUMNS, 6)):
            for i in range(size):
                row = {"player": f"{competition}-{group}-{i}", "team": competition, "position_group": group,
                       "competition": competition, "gender": gender}
                row.update({col: rng.gamma(2.0, 1.0) for col in columns})
                rows.append(row)
    pool = pd.DataFrame(rows)
    parts = []
    for group, part in pool.groupby("position_group", sort=False):
        columns = GK_PER90_FEATURE_COLUMNS if group == "Goalkeeper" else PER90_FEATURE_COLUMNS
        parts.append(part.join(normalize_within_competition(part, columns)))
    return pd.concat(parts).sort_index()


def _place(pool, owner, other):
    ranked = rank_matches(pool, PER90_LEAGUE_Z_COLUMNS, *owner)
    same_game = ranked[ranked["gender"] == pool.loc[pool["player"] == other[0], "gender"].iloc[0]]
    return list(same_game["player"]).index(other[0]) + 1


def test_pair_closeness_same_group_agrees_with_the_lookalike_lists():
    pool = _app_pool()
    a, b = ("M-Midfielder-0", "M"), ("W-Midfielder-3", "W")
    closeness = pair_closeness(pool, a, b)
    assert closeness.rank == min(_place(pool, a, b), _place(pool, b, a))
    assert closeness.list_position == "Midfielder"
    assert closeness.list_size == 8                                # the other game's midfielders
    assert closeness.list_gender == ("female" if closeness.from_a else "male")


def test_pair_closeness_across_positions_keeps_what_lz_hides():
    # A midfielder and a forward each exactly at their own group's average: identical (all-zero)
    # `_lz` vectors, though one makes 12 progressive passes per 90 and the other 4.
    pool = pd.DataFrame({
        "player": ["M1", "M2", "M3", "F1", "F2", "F3"], "team": "T", "competition": "C", "gender": "male",
        "position_group": ["Midfielder"] * 3 + ["Forward"] * 3,
    })
    for col in PER90_FEATURE_COLUMNS:
        pool[col] = 1.0
    pool["progressive_passes_p90"] = [10.0, 12.0, 14.0, 2.0, 4.0, 6.0]
    pool = pd.concat([
        part.join(normalize_within_competition(part, PER90_FEATURE_COLUMNS))
        for _, part in pool.groupby("position_group", sort=False)
    ]).sort_index()
    assert (pool.loc[1, PER90_LEAGUE_Z_COLUMNS] == pool.loc[4, PER90_LEAGUE_Z_COLUMNS]).all()

    closeness = pair_closeness(pool, ("M2", "T"), ("F2", "T"))
    assert closeness.list_position == "Outfield"
    assert closeness.standing_a["progressive_passes_p90"] > 0 > closeness.standing_b["progressive_passes_p90"]


def test_pair_closeness_refuses_a_keeper_against_an_outfielder_and_unknown_players():
    pool = _app_pool()
    with pytest.raises(ValueError):
        pair_closeness(pool, ("M-Goalkeeper-0", "M"), ("M-Forward-0", "M"))
    with pytest.raises(ValueError):
        pair_closeness(pool, ("Nobody", "M"), ("M-Forward-0", "M"))
    assert pair_closeness(pool, ("M-Goalkeeper-0", "M"), ("M-Goalkeeper-1", "M")).list_position == "Goalkeeper"


def _two_provider_pool():
    """`_app_pool`'s StatsBomb players plus six Wyscout midfielders, which carry only Wyscout's
    shorter stat list (no pressures or blocks), as app_data builds them."""
    rng = np.random.default_rng(1)
    _, wy_columns, _ = feature_columns_for("Midfielder", "wyscout")
    wyscout = pd.DataFrame([
        {"player": f"WY-Midfielder-{i}", "team": "Y", "position_group": "Midfielder",
         "competition": "WY", "gender": "male", **{col: rng.gamma(2.0, 1.0) for col in wy_columns}}
        for i in range(6)
    ])
    wyscout = wyscout.join(normalize_within_competition(wyscout, wy_columns))
    return pd.concat([_app_pool().assign(provider="statsbomb"), wyscout.assign(provider="wyscout")],
                     ignore_index=True)


def test_pair_closeness_stays_within_one_provider():
    pool = _two_provider_pool()
    closeness = pair_closeness(pool, ("WY-Midfielder-0", "Y"), ("WY-Midfielder-1", "Y"))
    assert closeness.list_size == 5                                 # Wyscout midfielders only
    assert "pressures_p90" not in closeness.standing_a.index
    with pytest.raises(ValueError, match="different data providers"):
        pair_closeness(pool, ("WY-Midfielder-0", "Y"), ("M-Midfielder-0", "M"))


def test_feature_columns_for_each_provider():
    _, statsbomb, _ = feature_columns_for("Forward")
    _, wyscout, wyscout_lz = feature_columns_for("Forward", "wyscout")
    assert {"pressures_p90", "blocks_p90"} <= set(statsbomb)
    assert set(wyscout) == set(statsbomb) - {"pressures_p90", "blocks_p90"}
    assert wyscout_lz == [f"{col}_lz" for col in wyscout]
    assert feature_columns_for("Goalkeeper", "wyscout")[1] == ["saves_p90", "goals_conceded_p90", "sweeper_actions_p90"]
