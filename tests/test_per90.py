"""Unit tests for src/per90.py: clock parsing, minutes and positions, action counts, and the
per-90 season tables built from them."""

import numpy as np
import pandas as pd
import pytest

from src import per90
from src.per90 import (
    ACTION_COLUMNS, DISPLAY_COUNT_COLUMNS, GK_ACTION_COLUMNS, _goalkeeper_per90_table, _parse_clock,
    compute_minutes_played, extract_goalkeeper_match_actions, extract_player_match_actions,
    build_goalkeeper_per90_features, build_player_per90_features, build_season_per90_tables,
    canonical_team_names, resolve_season_positions,
)


def test_parse_clock_with_stoppage_time():
    # StatsBomb's clock doesn't reset at half-time, so second-half stoppage reads e.g. 95:12.
    assert _parse_clock("95:12") == pytest.approx(95.2)


def test_parse_clock_zero():
    assert _parse_clock("00:00") == 0.0


def test_compute_minutes_played_sums_stints_and_picks_modal_position():
    lineups = {
        "Test FC": pd.DataFrame([{
            "player_name": "Test Player Full Name",
            "player_nickname": "Test Player",
            "positions": [
                {"from": "00:00", "to": "60:00", "position": "Center Back"},   # 60 min
                {"from": "60:00", "to": None, "position": "Right Back"},        # 30 min (to full time)
            ],
        }])
    }
    result = compute_minutes_played(lineups, match_duration=90.0)

    assert len(result) == 1
    row = result.iloc[0]
    assert row["player"] == "Test Player Full Name"
    assert row["nickname"] == "Test Player"  # kept for Transfermarkt matching
    assert row["team"] == "Test FC"
    assert row["minutes_played"] == pytest.approx(90.0)
    # Primary position is the one with the most minutes, not the last one played.
    assert row["position"] == "Center Back"


def test_resolve_season_positions_weights_by_minutes_not_match_count():
    # The Michail Antonio failure mode in miniature: a winger whose attacking
    # minutes are fragmented across three forward labels, plus four short defensive
    # cameos all sharing one label. A modal-per-match vote would pick Right Back
    # (4 matches) over any single forward label (1 match each) and call him a
    # defender; minutes-weighting at the group level must call him a forward.
    rows = (
        [{"player": "P", "nickname": None, "team": "T", "position": "Right Wing", "minutes_played": 90},
         {"player": "P", "nickname": None, "team": "T", "position": "Left Wing", "minutes_played": 90},
         {"player": "P", "nickname": None, "team": "T", "position": "Center Forward", "minutes_played": 90}]
        + [{"player": "P", "nickname": None, "team": "T", "position": "Right Back", "minutes_played": 20}
           for _ in range(4)]
    )
    result = resolve_season_positions(pd.DataFrame(rows))

    assert len(result) == 1
    row = result.iloc[0]
    # 270 forward minutes vs 80 defender minutes -> Forward, despite Right Back
    # being the single most *frequent* per-match label.
    assert row["position_group"] == "Forward"
    assert row["minutes_played"] == pytest.approx(350.0)


def test_resolve_season_positions_total_minutes_span_all_positions():
    # A genuine two-position player: total minutes must be the full season
    # presence (both positions summed), not just minutes in the winning group.
    rows = [
        {"player": "Q", "nickname": None, "team": "T", "position": "Center Midfield", "minutes_played": 600},
        {"player": "Q", "nickname": None, "team": "T", "position": "Center Back", "minutes_played": 300},
    ]
    result = resolve_season_positions(pd.DataFrame(rows)).iloc[0]
    assert result["position_group"] == "Midfielder"      # 600 > 300
    assert result["minutes_played"] == pytest.approx(900.0)
    assert result["nickname"] is None


def test_resolve_season_positions_keeps_the_nickname_a_match_left_blank():
    rows = [
        {"player": "Jorge Resurrección Merodio", "nickname": "Koke", "team": "T",
         "position": "Center Midfield", "minutes_played": 90},
        {"player": "Jorge Resurrección Merodio", "nickname": None, "team": "T",
         "position": "Center Midfield", "minutes_played": 90},
    ]
    assert resolve_season_positions(pd.DataFrame(rows)).iloc[0]["nickname"] == "Koke"


def test_extract_goalkeeper_match_actions_counts_by_type():
    # StatsBomb logs one keeper event per shot. Only on-target shots count for a keeper, as a save
    # or a goal, penalties included. "Shot Faced" (off target, blocked) and a save of a shot that
    # was going wide ("Shot Saved Off Target") don't.
    shot_outcomes = [
        "Shot Faced", "Shot Faced", "Shot Saved Off Target", "Shot Saved", "Shot Saved to Post",
        "Penalty Saved", "Goal Conceded", "Penalty Conceded",
    ]
    other_actions = ["Collected", "Punch", "Keeper Sweeper", "Save"]  # "Save" isn't shot-linked
    events = pd.DataFrame(
        [{"type": "Goal Keeper", "player": "Keeper A", "team": "T", "goalkeeper_type": t}
         for t in shot_outcomes + other_actions]
        # An outfield event in the same match must not be counted as a GK action.
        + [{"type": "Pass", "player": "Midfielder B", "team": "T", "goalkeeper_type": np.nan}]
    )
    result = extract_goalkeeper_match_actions(events).set_index(["player", "team"])
    row = result.loc[("Keeper A", "T")]
    assert "shots_faced" not in result.columns
    assert row["saves"] == 3
    assert row["goals_conceded"] == 2
    assert row["claims"] == 1
    assert row["punches"] == 1
    assert row["sweeper_actions"] == 1
    assert "Midfielder B" not in result.index.get_level_values("player")


def test_goalkeeper_save_pct_is_saves_over_on_target_shots():
    season_minutes = pd.DataFrame({
        "player": ["Keeper A", "Keeper B"], "nickname": [None, None], "team": ["T", "U"],
        "position_group": ["Goalkeeper", "Goalkeeper"], "minutes_played": [1800.0, 1800.0],
    })
    actions = pd.DataFrame({
        "player": ["Keeper A", "Keeper B"], "team": ["T", "U"],
        "saves": [6, 0], "goals_conceded": [2, 0],
        "claims": [0, 0], "punches": [0, 0], "sweeper_actions": [0, 0],
    })
    table = _goalkeeper_per90_table(season_minutes, actions, min_minutes=900).set_index("player")
    assert table.loc["Keeper A", "save_pct"] == 0.75  # 6 saves from 8 shots on target
    assert table.loc["Keeper B", "save_pct"] == 0.0  # nothing on target: 0, not NaN


def test_extract_goalkeeper_match_actions_handles_zero_gk_events():
    # Sparser version of the same sparse-column family as features.py's Barcelona 2020/21 fix:
    # if a match has zero "Goal Keeper" events at all, `goalkeeper_type` never appears as a
    # column in `events`, not just as a missing flag on an existing row.
    events = pd.DataFrame([
        {"type": "Pass", "player": "Midfielder B", "team": "T"},
    ])
    result = extract_goalkeeper_match_actions(events)
    assert len(result) == 0
    assert list(result.columns) == [
        "player", "team", "saves", "goals_conceded", "claims", "punches", "sweeper_actions",
    ]


def test_extract_player_match_actions_counts_clearances_and_blocks():
    # Neither sub-type needs a safe_column guard (unlike shot_body_part/goalkeeper_type):
    # both filter on the always-present `type` column, never touch an optional sub-field.
    # Uses "Pressure" (not "Pass") for the unrelated event — a bare Pass row would hit the
    # progressive-passes code path, which needs location/pass_end_location columns this
    # minimal frame doesn't carry, unrelated to what this test is actually checking.
    events = pd.DataFrame([
        {"type": "Clearance", "player": "Defender A", "team": "T"},
        {"type": "Clearance", "player": "Defender A", "team": "T"},
        {"type": "Block", "player": "Defender A", "team": "T"},
        {"type": "Pressure", "player": "Midfielder B", "team": "T"},
    ])
    result = extract_player_match_actions(events).set_index(["player", "team"])
    assert result.loc[("Defender A", "T"), "clearances"] == 2
    assert result.loc[("Defender A", "T"), "blocks"] == 1
    assert result.loc[("Midfielder B", "T"), "clearances"] == 0
    assert result.loc[("Midfielder B", "T"), "blocks"] == 0


def test_extract_player_match_actions_handles_zero_clearances_and_blocks():
    events = pd.DataFrame([{"type": "Pressure", "player": "Midfielder B", "team": "T"}])
    result = extract_player_match_actions(events)
    assert result.loc[0, "clearances"] == 0
    assert result.loc[0, "blocks"] == 0


def test_extract_player_match_actions_goals_include_penalties_but_np_goals_do_not():
    # The whole point of the display-only `goals` column: it counts penalties, while the
    # modelling `non_penalty_goals` column strips them. A penalty-heavy scorer must show up
    # in `goals` but not be rewarded for it in the clustering feature.
    events = pd.DataFrame([
        {"type": "Shot", "player": "Striker A", "team": "T", "shot_outcome": "Goal", "shot_type": "Open Play"},
        {"type": "Shot", "player": "Striker A", "team": "T", "shot_outcome": "Goal", "shot_type": "Penalty"},
        {"type": "Shot", "player": "Striker A", "team": "T", "shot_outcome": "Saved", "shot_type": "Open Play"},
    ])
    result = extract_player_match_actions(events).set_index(["player", "team"])
    assert result.loc[("Striker A", "T"), "goals"] == 2  # open-play + penalty
    assert result.loc[("Striker A", "T"), "non_penalty_goals"] == 1  # penalty excluded


def _fake_season_sources(monkeypatch, loaded):
    """Patch every loader the season build touches: two matches, one outfielder over the
    minutes floor, one under it, one goalkeeper. `loaded` records each events load."""
    monkeypatch.setattr(per90, "load_matches", lambda comp, season: pd.DataFrame(
        {"match_id": [1, 2], "home_team": ["T", "T"], "away_team": ["U", "U"]}))

    def fake_events(match_id):
        loaded.append(match_id)
        return pd.DataFrame({"minute": [90, 90], "team": ["T", "U"]})

    monkeypatch.setattr(per90, "load_events", fake_events)
    monkeypatch.setattr(per90, "load_lineups", lambda match_id: {"T": None, "U": None})
    monkeypatch.setattr(per90, "compute_minutes_played",
                        lambda lineups, duration: pd.DataFrame({"player": ["x"], "team": ["T"]}))
    monkeypatch.setattr(per90, "resolve_season_positions", lambda minutes: pd.DataFrame({
        "player": ["Striker", "Sub", "Keeper"],
        "nickname": [None, None, None],
        "team": ["T", "T", "T"],
        "position_group": ["Forward", "Defender", "Goalkeeper"],
        "minutes_played": [1800.0, 120.0, 1800.0],
    }))
    outfield_counts = {col: [1, 1] for col in ACTION_COLUMNS + DISPLAY_COUNT_COLUMNS}
    monkeypatch.setattr(per90, "extract_player_match_actions", lambda events: pd.DataFrame(
        {"player": ["Striker", "Sub"], "team": ["T", "T"], **outfield_counts}))
    monkeypatch.setattr(per90, "extract_goalkeeper_match_actions", lambda events: pd.DataFrame(
        {"player": ["Keeper"], "team": ["T"], **{col: [2] for col in GK_ACTION_COLUMNS}}))


def test_build_season_per90_tables_matches_the_separate_builders_in_one_pass(monkeypatch):
    loaded = []
    _fake_season_sources(monkeypatch, loaded)
    outfield_alone = build_player_per90_features(9, 9)
    goalkeepers_alone = build_goalkeeper_per90_features(9, 9)
    assert loaded == [1, 2, 1, 2]  # the separate builders read every match twice

    loaded.clear()
    outfield, goalkeepers = build_season_per90_tables(9, 9)

    assert loaded == [1, 2]  # one pass
    pd.testing.assert_frame_equal(outfield, outfield_alone)
    pd.testing.assert_frame_equal(goalkeepers, goalkeepers_alone)
    assert list(outfield["player"]) == ["Striker"]  # floor and goalkeeper split still applied
    assert list(goalkeepers["player"]) == ["Keeper"]


def test_canonical_team_names_keeps_sheet_names_and_maps_the_one_short_name():
    sheet = ("Olympique de Marseille", "Lorient")
    assert canonical_team_names(["Lorient", "Olympique de Marseille"], *sheet) == {
        "Lorient": "Lorient", "Olympique de Marseille": "Olympique de Marseille",
    }
    assert canonical_team_names(["Marseille", "Lorient"], *sheet) == {
        "Marseille": "Olympique de Marseille", "Lorient": "Lorient",
    }


def test_canonical_team_names_refuses_to_guess_when_both_names_differ():
    with pytest.raises(ValueError):
        canonical_team_names(["Marseille", "FC Lorient"], "Olympique de Marseille", "Lorient")


def test_season_build_merges_a_club_named_two_ways_into_one_row(monkeypatch):
    # The real case: StatsBomb's lineups say "Marseille" in some matches and the full name in
    # others, which split Mandanda's season into two rows before the names were mapped.
    sheet = {"home_team": "Olympique de Marseille", "away_team": "Lorient"}
    monkeypatch.setattr(per90, "load_matches", lambda comp, season: pd.DataFrame(
        [{"match_id": 1, **sheet}, {"match_id": 2, **sheet}]))
    marseille_name = {1: "Marseille", 2: "Olympique de Marseille"}
    monkeypatch.setattr(per90, "load_events", lambda match_id: pd.DataFrame(
        {"minute": [90, 90], "team": [marseille_name[match_id], "Lorient"]}))
    monkeypatch.setattr(per90, "load_lineups", lambda match_id: {
        marseille_name[match_id]: None, "Lorient": None})
    monkeypatch.setattr(per90, "compute_minutes_played", lambda lineups, duration: pd.DataFrame(
        {"player": ["Steve Mandanda"], "nickname": [None],
         "team": [next(t for t in lineups if t != "Lorient")],
         "position": ["Goalkeeper"], "minutes_played": [90.0]}))

    def keeper_actions(events):
        team = next(t for t in events["team"] if t != "Lorient")
        return pd.DataFrame({"player": ["Steve Mandanda"], "team": [team], "saves": [3]})

    season_minutes, (actions,) = per90._build_season_minutes_and_actions(7, 27, keeper_actions)

    assert season_minutes[["player", "team", "minutes_played"]].values.tolist() == [
        ["Steve Mandanda", "Olympique de Marseille", 180.0]
    ]
    assert set(actions["team"]) == {"Olympique de Marseille"}


def test_a_pass_that_set_up_a_goal_is_an_assist_not_a_key_pass():
    # StatsBomb flags it pass_goal_assist only (never also pass_shot_assist), so the two counts
    # never overlap; the app labels key passes "excl. Assists" for that reason.
    events = pd.DataFrame([
        {"type": "Pass", "player": "Ozil", "team": "T", "pass_goal_assist": True,
         "pass_shot_assist": np.nan, "pass_outcome": np.nan, "location": [80, 40], "pass_end_location": [100, 40]},
        {"type": "Pass", "player": "Ozil", "team": "T", "pass_goal_assist": np.nan,
         "pass_shot_assist": True, "pass_outcome": np.nan, "location": [80, 40], "pass_end_location": [85, 40]},
    ])
    row = extract_player_match_actions(events).set_index("player").loc["Ozil"]
    assert row["assists"] == 1
    assert row["key_passes"] == 1
