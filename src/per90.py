"""Per-90 player tables from raw StatsBomb events and lineups: Module B's extraction half.

Minutes from lineup stints, one position group per player-season, action counts per match, and
the per-90 tables (outfield and goalkeepers) the similarity pool starts from. Split out of
`similarity.py` on 2026-12-06. Since 2026-11-15 the app build reads the same tables from the dbt
marts (`src/warehouse_tables.py`), so this module is the pandas reference the warehouse's parity
tests hold equal, and the `--from-pandas` path. `similarity.py` keeps what comes after: league
normalisation, clustering and the lookups.

SkillCorner physical metrics are built separately (`build_physical_per90_features`) and are NOT
joined to the same players: SkillCorner's open data covers Australian A-League broadcast tracking
with zero player overlap with the StatsBomb competitions used here. The two are standalone
demonstrations (event data vs. physical tracking), not a fused per-player dataset (see DATA.md).
"""

import numpy as np
import pandas as pd

from src.data_loader import (
    load_events, load_lineups, load_matches, load_skillcorner_tracking,
    safe_bool_column, safe_column,
)

# Common broadcast-tracking thresholds for classifying running intensity (km/h).
HIGH_SPEED_RUNNING_THRESHOLD_KMH = 19.8
SPRINT_THRESHOLD_KMH = 25.2

# StatsBomb's standard position taxonomy collapsed into four broad groups. Each group is clustered
# separately, and goalkeepers on their own feature set (`GK_ACTION_COLUMNS`): their profile
# (saves, claims, sweeping) has almost nothing in common with outfield metrics.
POSITION_GROUPS = {
    "Goalkeeper": "Goalkeeper",
    "Right Back": "Defender",
    "Right Center Back": "Defender",
    "Center Back": "Defender",
    "Left Center Back": "Defender",
    "Left Back": "Defender",
    "Right Wing Back": "Defender",
    "Left Wing Back": "Defender",
    "Right Defensive Midfield": "Midfielder",
    "Center Defensive Midfield": "Midfielder",
    "Left Defensive Midfield": "Midfielder",
    "Right Midfield": "Midfielder",
    "Right Center Midfield": "Midfielder",
    "Center Midfield": "Midfielder",
    "Left Center Midfield": "Midfielder",
    "Left Midfield": "Midfielder",
    "Right Attacking Midfield": "Midfielder",
    "Center Attacking Midfield": "Midfielder",
    "Left Attacking Midfield": "Midfielder",
    "Right Wing": "Forward",
    "Left Wing": "Forward",
    "Right Center Forward": "Forward",
    "Center Forward": "Forward",
    "Left Center Forward": "Forward",
    "Striker": "Forward",
    "Secondary Striker": "Forward",
}

# The three outfield groups, in the order the docs list them. Goalkeepers are clustered separately.
OUTFIELD_GROUPS = ["Defender", "Midfielder", "Forward"]



def _parse_clock(time_str):
    """Convert a StatsBomb 'MM:SS' clock string to minutes as a float.

    StatsBomb's match clock does not reset at half-time (e.g. second-half
    stoppage time reads '95:12'), so this is a plain minutes+seconds/60
    conversion, not a period-relative one.
    """
    minutes, seconds = time_str.split(":")
    return int(minutes) + int(seconds) / 60


def compute_minutes_played(lineups, match_duration):
    """Compute total minutes played and primary position per player for one match.

    Uses StatsBomb's `lineups` endpoint, which already tracks each player's
    on-pitch stints (start/end time, reason, position) directly — this is
    more reliable than reconstructing minutes from Starting XI + Substitution
    events, since `lineups` also captures in-match position changes
    ("Tactical Shift") that the raw event stream doesn't label as cleanly.

    Args:
        lineups (dict[str, pandas.DataFrame]): output of `data_loader.load_lineups`.
        match_duration (float): final whistle minute for this match (e.g. the
            max `minute` value across that match's events), used to close out
            stints with no recorded end time (player still on at full time).

    Returns:
        pandas.DataFrame: one row per player with `player`, `nickname`
            (StatsBomb's popular name for him, e.g. "Koke"; missing when it
            records none), `team`, `position` (their most-played position
            that match), and `minutes_played`.
    """
    records = []
    for team, lineup_df in lineups.items():
        for _, player_row in lineup_df.iterrows():
            minutes_by_position = {}
            for stint in player_row["positions"]:
                start = _parse_clock(stint["from"])
                end = _parse_clock(stint["to"]) if stint["to"] else match_duration
                duration = max(end - start, 0)
                minutes_by_position[stint["position"]] = (
                    minutes_by_position.get(stint["position"], 0) + duration
                )

            if not minutes_by_position:
                continue

            primary_position = max(minutes_by_position, key=minutes_by_position.get)
            records.append({
                "player": player_row["player_name"],
                # The name Transfermarkt lists the player under (market_value.py matches on it).
                "nickname": player_row.get("player_nickname"),
                "team": team,
                "position": primary_position,
                "minutes_played": sum(minutes_by_position.values()),
            })

    return pd.DataFrame(records)


def resolve_season_positions(minutes_df):
    """Assign each player's season position group by total minutes, not match count.

    `minutes_df` is the concatenated per-match output of `compute_minutes_played`:
    one row per (player, team, match) carrying that match's primary position and
    the player's minutes in it. The naive aggregation — take the *modal* per-match
    position — has a real failure mode for versatile players. When a player's
    attacking minutes are spread across several position labels (Right Wing /
    Left Wing / Centre Forward) while their occasional defensive cameos all share
    one label (Right Back), the single defensive label can win a per-match *count*
    vote even though attacking minutes dominate the season. It was first suspected
    of Michail Antonio in S6 and turned out *not* to apply to him (his plurality really
    is right-back / wing-back, see notebook 03), but it did reclassify 10 other hybrids.

    The fix resolves the position *group* from summed minutes: total each player's
    minutes per group across the season and take the argmax. Summing at the group
    level (not the raw position level) is deliberate — it reunites the fragmented
    RW/LW/CF minutes into one "Forward" total before comparing, so attacking time
    can't be split into losing the vote to a single consistent defensive label.
    The representative `position` is then the highest-minutes position within the
    winning group. Total `minutes_played` is the player's full season presence
    (across every position, mapped or not), unchanged from before — only the group
    assignment logic changes.

    Args:
        minutes_df (pandas.DataFrame): concatenated per-match output of
            `compute_minutes_played`, with `player`, `nickname`, `team`,
            `position`, `minutes_played`.

    Returns:
        pandas.DataFrame: one row per (player, team) with `nickname` (the most
            common one across his matches), `minutes_played` (season total),
            `position_group`, and `position`. Players whose every
            recorded position is outside `POSITION_GROUPS` are dropped (no group
            to assign) — this never happens for standard StatsBomb position labels.
    """
    df = minutes_df.copy()
    df["position_group"] = df["position"].map(POSITION_GROUPS)

    records = []
    for (player, team), player_df in df.groupby(["player", "team"]):
        mapped = player_df.dropna(subset=["position_group"])
        if mapped.empty:
            continue

        # Winning group = most season minutes; winning position = most minutes
        # within that group. Ties resolve to whichever label sorts first (idxmax).
        primary_group = mapped.groupby("position_group")["minutes_played"].sum().idxmax()
        in_group = mapped[mapped["position_group"] == primary_group]
        primary_position = in_group.groupby("position")["minutes_played"].sum().idxmax()
        nicknames = player_df["nickname"].dropna()

        records.append({
            "player": player,
            "nickname": nicknames.mode().iloc[0] if len(nicknames) else None,
            "team": team,
            # Full presence across all positions (incl. any unmapped), so the
            # min_minutes filter still measures total pitch time, not time-in-group.
            "minutes_played": player_df["minutes_played"].sum(),
            "position_group": primary_group,
            "position": primary_position,
        })

    return pd.DataFrame(records)


def extract_player_match_actions(events):
    """Count per-player action totals for one match, for later per-90 conversion.

    Args:
        events (pandas.DataFrame): full event stream for one match.

    Returns:
        pandas.DataFrame: one row per (player, team), with raw counts of
            non-penalty goals, shots, key passes, assists, completed
            dribbles, progressive passes, pressures, interceptions,
            tackles, clearances, and blocks. These are summed across a
            season and divided by total minutes in
            `build_player_per90_features` — counting here and dividing
            later (rather than computing a per-match rate) avoids
            small-sample distortion from any single match.
    """
    shots = events[events["type"] == "Shot"].copy()
    shots["shot_outcome"] = safe_column(shots, "shot_outcome")
    shots["shot_type"] = safe_column(shots, "shot_type")
    non_penalty_goals = (
        shots[(shots["shot_outcome"] == "Goal") & (shots["shot_type"] != "Penalty")]
        .groupby(["player", "team"]).size().rename("non_penalty_goals")
    )
    # Goals *including* penalties — display-only (see DISPLAY_COUNT_COLUMNS), never fed to
    # clustering/xG. Penalties convert at ~100%, so counting them in the similarity features
    # would just reward penalty-takers as if it were open-play scoring skill; the headline
    # "career goals" number a human reads (and outliers like a penalty-heavy centre-back)
    # still want the real total, so both live in the table for different jobs.
    goals = (
        shots[shots["shot_outcome"] == "Goal"]
        .groupby(["player", "team"]).size().rename("goals")
    )
    shot_counts = shots.groupby(["player", "team"]).size().rename("shots")

    passes = events[events["type"] == "Pass"].copy()
    # StatsBomb sets `pass_shot_assist` only when the shot didn't score; a pass that set up a goal
    # gets `pass_goal_assist` instead. So key_passes and assists never overlap (no double count
    # when clustering), and key_passes alone is lower than the usual "key passes" figure.
    key_passes = (
        passes[safe_bool_column(passes, "pass_shot_assist")]
        .groupby(["player", "team"]).size().rename("key_passes")
    )
    assists = (
        passes[safe_bool_column(passes, "pass_goal_assist")]
        .groupby(["player", "team"]).size().rename("assists")
    )
    # "Progressive" here means a completed pass that advances the ball at least
    # 10 yards toward the opponent's goal. StatsBomb coordinates are already
    # direction-normalised (attacking goal always at x=120 regardless of period
    # or team), so a plain x-delta works without tracking attacking direction.
    completed_passes = passes[safe_column(passes, "pass_outcome").isna()].copy()
    if len(completed_passes):
        dx = completed_passes["pass_end_location"].apply(lambda loc: loc[0]) - \
            completed_passes["location"].apply(lambda loc: loc[0])
        progressive_passes = (
            completed_passes[dx >= 10].groupby(["player", "team"]).size().rename("progressive_passes")
        )
    else:
        # Not just `pd.Series(dtype=int)` — that has a plain default RangeIndex, not the
        # 2-level (player, team) MultiIndex every other action Series here carries even when
        # empty. Mixing the two shapes in the `pd.concat` below silently corrupted the whole
        # result's index (reset_index() stopped producing player/team columns at all) whenever
        # this was the only all-empty column — unreachable with real match data (StatsBomb
        # matches always have passes) but a real landmine, found by testing zero-Pass synthetic
        # events for the new clearances/blocks columns, not by hitting it in production.
        progressive_passes = completed_passes.groupby(["player", "team"]).size().rename("progressive_passes")

    dribbles = events[events["type"] == "Dribble"].copy()
    dribbles_completed = (
        dribbles[safe_column(dribbles, "dribble_outcome") == "Complete"]
        .groupby(["player", "team"]).size().rename("dribbles_completed")
    )

    pressures = (
        events[events["type"] == "Pressure"]
        .groupby(["player", "team"]).size().rename("pressures")
    )
    interceptions = (
        events[events["type"] == "Interception"]
        .groupby(["player", "team"]).size().rename("interceptions")
    )
    duels = events[events["type"] == "Duel"].copy()
    tackles = (
        duels[safe_column(duels, "duel_type") == "Tackle"]
        .groupby(["player", "team"]).size().rename("tackles")
    )
    # StatsBomb has no separate "goal-line clearance" sub-type (checked against the real
    # `Clearance` event schema before writing this — its only sub-fields are body part /
    # aerial-won flags, no last-ditch-ness label) — a plain clearance count is the closest
    # available proxy for that kind of defending, so that's what this is, not a sofascore-
    # style "last-ditch" stat masquerading as something more specific.
    clearances = (
        events[events["type"] == "Clearance"]
        .groupby(["player", "team"]).size().rename("clearances")
    )
    blocks = (
        events[events["type"] == "Block"]
        .groupby(["player", "team"]).size().rename("blocks")
    )

    actions = pd.concat(
        [non_penalty_goals, goals, shot_counts, key_passes, assists, progressive_passes,
         dribbles_completed, pressures, interceptions, tackles, clearances, blocks],
        axis=1,
    ).fillna(0)
    return actions.reset_index()


ACTION_COLUMNS = [
    "non_penalty_goals", "shots", "key_passes", "assists", "progressive_passes",
    "dribbles_completed", "pressures", "interceptions", "tackles", "clearances", "blocks",
]

# Counted per match alongside ACTION_COLUMNS but deliberately NOT part of it: display-only
# season totals that must never enter clustering / PCA / radar / percentiles. `goals` here is
# the real total incl. penalties (the human-readable "career goals" number and the lever for
# spotting penalty-inflated tallies); ACTION_COLUMNS' `non_penalty_goals` is the modelling one.
DISPLAY_COUNT_COLUMNS = ["goals"]

# The exact columns `build_player_per90_features` returns, in order. One list so a cached copy of
# that table (pipeline.py's) can be checked against the current code instead of trusted blindly.
PER90_TABLE_COLUMNS = (
    ["player", "nickname", "team", "position_group", "minutes_played"]
    + ACTION_COLUMNS + DISPLAY_COUNT_COLUMNS + [f"{col}_p90" for col in ACTION_COLUMNS]
)


# A keeper's shots count only when on target, and every on-target shot ends as a save or a goal.
# StatsBomb logs one goalkeeper event per shot (checked on 150 real matches, 2026-10-02); these are
# the on-target types, penalties included. Left out: "Shot Faced", the remainder (off target,
# blocked, post), and "Shot Saved Off Target", a save of a shot that was going wide, which
# StatsBomb's own shot outcome counts as off target. Reading "Shot Faced" as every shot made save %
# = saves / "Shot Faced" (~38% median instead of ~70%) until 2026-10-02.
GK_SAVE_TYPES = ["Shot Saved", "Shot Saved to Post", "Penalty Saved", "Penalty Saved to Post"]
GK_CONCEDED_TYPES = ["Goal Conceded", "Penalty Conceded"]


def extract_goalkeeper_match_actions(events):
    """Count per-goalkeeper action totals for one match, for later per-90 conversion.

    Mirrors `extract_player_match_actions`'s counting-not-rating approach, but reads the
    `Goal Keeper` event type's `goalkeeper_type` sub-classification: a keeper's meaningful
    actions (saves, claims, sweeping) live inside that one event type, which the outfield
    columns never touch. See `GK_SAVE_TYPES` for which shots count.

    Args:
        events (pandas.DataFrame): full event stream for one match.

    Returns:
        pandas.DataFrame: one row per (player, team), with raw counts of saves and goals
            conceded (together, the shots on target, penalties included), claims, punches, and
            sweeper actions.
    """
    gk_events = events[events["type"] == "Goal Keeper"].copy()
    gk_events["goalkeeper_type"] = safe_column(gk_events, "goalkeeper_type")

    saves = (
        gk_events[gk_events["goalkeeper_type"].isin(GK_SAVE_TYPES)]
        .groupby(["player", "team"]).size().rename("saves")
    )
    goals_conceded = (
        gk_events[gk_events["goalkeeper_type"].isin(GK_CONCEDED_TYPES)]
        .groupby(["player", "team"]).size().rename("goals_conceded")
    )
    claims = (
        gk_events[gk_events["goalkeeper_type"] == "Collected"]
        .groupby(["player", "team"]).size().rename("claims")
    )
    punches = (
        gk_events[gk_events["goalkeeper_type"] == "Punch"]
        .groupby(["player", "team"]).size().rename("punches")
    )
    sweeper_actions = (
        gk_events[gk_events["goalkeeper_type"] == "Keeper Sweeper"]
        .groupby(["player", "team"]).size().rename("sweeper_actions")
    )

    actions = pd.concat(
        [saves, goals_conceded, claims, punches, sweeper_actions], axis=1,
    ).fillna(0)
    return actions.reset_index()


GK_ACTION_COLUMNS = ["saves", "goals_conceded", "claims", "punches", "sweeper_actions"]


def canonical_team_names(names, home_team, away_team):
    """Map the team names one match's lineups or events use onto its match-sheet names.

    StatsBomb sometimes names a club differently inside a match than on the season's match
    list: in Ligue 1 2015/16, "Marseille" for "Olympique de Marseille" and "Caen" for "Stade
    Malherbe Caen" in some matches. Grouping a season by (player, team) then split those players
    into two half-season rows (found 2026-10-02: Mandanda's 3,361 minutes became 2,334 + 1,027).
    A match has exactly two teams, so a single unknown name can only be the one sheet name left.

    Args:
        names (iterable[str]): the team names one source uses for this match.
        home_team (str): the match sheet's home team name.
        away_team (str): the match sheet's away team name.

    Returns:
        dict[str, str]: each name in `names` -> its match-sheet name.

    Raises:
        ValueError: if more than one name is unknown, so the mapping would be a guess.
    """
    sheet = {home_team, away_team}
    mapping = {name: name for name in names if name in sheet}
    unknown = [name for name in names if name not in sheet]
    leftover = sheet - set(mapping.values())
    if len(unknown) == 1 and len(leftover) == 1:
        mapping[unknown[0]] = leftover.pop()
    elif unknown:
        raise ValueError(
            f"Can't map team names {unknown} onto the match sheet ({home_team} vs {away_team})"
        )
    return mapping


def _build_season_minutes_and_actions(competition_id, season_id, *extractors):
    """Shared season-build loop: minutes played + each action extractor's per-match counts.

    Factored out of `build_player_per90_features`/`build_goalkeeper_per90_features` — both
    need the same per-match minutes/lineup iteration, differing only in *which* actions get
    counted from each match's events (outfield vs. goalkeeper). Takes several extractors so one
    pass can feed both tables (`build_season_per90_tables`): loading a match is over a third of
    the per-match cost, so reading every match twice was waste in the app build (2026-10-02).
    Safe because no extractor modifies `events` in place (each filters, then copies).

    Args:
        competition_id (int): StatsBomb competition id.
        season_id (int): StatsBomb season id.
        *extractors (callable): one or more of `extract_player_match_actions` /
            `extract_goalkeeper_match_actions` — one match's events in, one row per
            (player, team) of that match's raw action counts out.

    Returns:
        tuple[pandas.DataFrame, list[pandas.DataFrame]]: (season_minutes, actions) — the
            minutes-weighted position table (`resolve_season_positions`) and, per extractor
            in the order given, the concatenated raw per-match action counts, not yet summed
            or per-90'd.
    """
    matches = load_matches(competition_id, season_id)

    all_minutes = []
    all_actions = [[] for _ in extractors]
    for match in matches.itertuples(index=False):
        events = load_events(match.match_id)
        match_duration = events["minute"].max()
        lineups = load_lineups(match.match_id)

        # Lineups and events each get their own mapping: either source may use a short name.
        lineup_names = canonical_team_names(lineups, match.home_team, match.away_team)
        event_names = canonical_team_names(
            events["team"].dropna().unique(), match.home_team, match.away_team
        )

        match_minutes = compute_minutes_played(lineups, match_duration)
        match_minutes["team"] = match_minutes["team"].map(lineup_names)
        match_minutes["match_id"] = match.match_id
        all_minutes.append(match_minutes)

        for extractor_actions, extract_match_actions in zip(all_actions, extractors):
            match_actions = extract_match_actions(events)
            match_actions["team"] = match_actions["team"].map(event_names)
            match_actions["match_id"] = match.match_id
            extractor_actions.append(match_actions)

    minutes_df = pd.concat(all_minutes, ignore_index=True)
    actions = [pd.concat(frames, ignore_index=True) for frames in all_actions]

    # Minutes-weighted position assignment (see resolve_season_positions): assign
    # each player to the group they logged the most season minutes in, not their
    # modal per-match position — the latter mislabels versatile players whose
    # attacking minutes are split across several labels (10 hybrids in Phase 2).
    return resolve_season_positions(minutes_df), actions


def _outfield_per90_table(season_minutes, actions_df, min_minutes):
    """Season minutes + raw outfield action counts → `build_player_per90_features`' table.

    Pure: the half of the outfield build that runs after the season loop, split out so
    `build_season_per90_tables` can share one loop with the goalkeeper table.

    Args:
        season_minutes (pandas.DataFrame): first output of `_build_season_minutes_and_actions`.
        actions_df (pandas.DataFrame): `extract_player_match_actions` counts for the season.
        min_minutes (float): see `build_player_per90_features`.

    Returns:
        pandas.DataFrame: exactly `PER90_TABLE_COLUMNS`, one row per outfield player.
    """
    count_columns = ACTION_COLUMNS + DISPLAY_COUNT_COLUMNS
    season_actions = (
        actions_df.groupby(["player", "team"])[count_columns].sum().reset_index()
    )

    features = season_minutes.merge(season_actions, on=["player", "team"], how="left")
    features[count_columns] = features[count_columns].fillna(0)

    features = features[features["minutes_played"] >= min_minutes]
    features = features[features["position_group"] != "Goalkeeper"]

    # Per-90 rates only for the modelling columns; DISPLAY_COUNT_COLUMNS stay raw season totals
    # (a "goals incl. penalties" per-90 rate would be a stat nobody asked for and easy to misread).
    for col in ACTION_COLUMNS:
        features[f"{col}_p90"] = features[col] / features["minutes_played"] * 90

    return features[PER90_TABLE_COLUMNS].reset_index(drop=True)


def _goalkeeper_per90_table(season_minutes, actions_df, min_minutes):
    """Season minutes + raw goalkeeper action counts → `build_goalkeeper_per90_features`' table.

    Pure: the goalkeeper counterpart of `_outfield_per90_table`, split out for the same reason.

    Args:
        season_minutes (pandas.DataFrame): first output of `_build_season_minutes_and_actions`.
        actions_df (pandas.DataFrame): `extract_goalkeeper_match_actions` counts for the season.
        min_minutes (float): see `build_goalkeeper_per90_features`.

    Returns:
        pandas.DataFrame: one row per goalkeeper (columns as `build_goalkeeper_per90_features`).
    """
    season_actions = (
        actions_df.groupby(["player", "team"])[GK_ACTION_COLUMNS].sum().reset_index()
    )

    features = season_minutes.merge(season_actions, on=["player", "team"], how="left")
    features[GK_ACTION_COLUMNS] = features[GK_ACTION_COLUMNS].fillna(0)

    features = features[features["minutes_played"] >= min_minutes]
    features = features[features["position_group"] == "Goalkeeper"].copy()

    # Share of on-target shots stopped (penalties included): every on-target shot ends as either
    # a save or a goal, so saves + goals conceded is the denominator.
    on_target = features["saves"] + features["goals_conceded"]
    features["save_pct"] = (features["saves"] / on_target).where(on_target > 0, 0.0)
    for col in GK_ACTION_COLUMNS:
        features[f"{col}_p90"] = features[col] / features["minutes_played"] * 90

    keep_columns = ["player", "nickname", "team", "position_group", "minutes_played", "save_pct"] + \
        GK_ACTION_COLUMNS + [f"{col}_p90" for col in GK_ACTION_COLUMNS]
    return features[keep_columns].reset_index(drop=True)


def build_player_per90_features(competition_id, season_id, min_minutes=900):
    """Build a per-90, per-player feature table for one competition/season.

    Args:
        competition_id (int): StatsBomb competition id.
        season_id (int): StatsBomb season id.
        min_minutes (float): drop players below this many total minutes —
            per-90 rates from a handful of substitute appearances are noisy
            and would distort clustering (e.g. one lucky shot in 10 minutes
            looks like a strong goal-scoring rate).

    Returns:
        pandas.DataFrame: one row per player, with `position_group`,
            `minutes_played`, one raw season-total `<action>` column and one
            `<action>_p90` rate column per entry in `ACTION_COLUMNS` — the
            raw totals are kept alongside the rates (not just an intermediate
            dropped after dividing) since a whole-number season total (e.g.
            "24 goals") is what a human reads as the headline number, while
            the per-90 rate is what clustering/percentiles actually compare
            on. Goalkeepers are excluded — see `build_goalkeeper_per90_features`
            for their own feature set.
    """
    season_minutes, (actions_df,) = _build_season_minutes_and_actions(
        competition_id, season_id, extract_player_match_actions
    )
    return _outfield_per90_table(season_minutes, actions_df, min_minutes)


def build_goalkeeper_per90_features(competition_id, season_id, min_minutes=900):
    """Build a per-90, per-goalkeeper feature table for one competition/season.

    A separate function rather than a branch inside `build_player_per90_features` on
    purpose: a keeper's tackles/progressive-passes rate is meaningless (they're all near
    zero), so reusing `ACTION_COLUMNS` would just rediscover "this player is a goalkeeper"
    rather than distinguish *between* keepers. `GK_ACTION_COLUMNS` (saves, goals conceded,
    claims, punches, sweeper actions) is the goalkeeper-appropriate analogue of the same
    counting-not-rating approach.

    Args:
        competition_id (int): StatsBomb competition id.
        season_id (int): StatsBomb season id.
        min_minutes (float): as `build_player_per90_features` — drop keepers below this
            many total minutes.

    Returns:
        pandas.DataFrame: one row per goalkeeper, with `minutes_played`, `save_pct` (saves /
            on-target shots, from raw season totals so it reads as a plain ratio; 0 for a keeper
            who faced none), and one raw season-total
            `<action>` column plus one `<action>_p90` rate column per `GK_ACTION_COLUMNS` entry
            (same "keep both" reasoning as `build_player_per90_features`: "112 saves" is the
            headline a human reads, the per-90 rate is what comparisons use).
    """
    season_minutes, (actions_df,) = _build_season_minutes_and_actions(
        competition_id, season_id, extract_goalkeeper_match_actions
    )
    return _goalkeeper_per90_table(season_minutes, actions_df, min_minutes)


def build_season_per90_tables(competition_id, season_id, min_minutes=900):
    """Outfield and goalkeeper per-90 tables for one competition/season, from one pass.

    Same output as `build_player_per90_features` plus `build_goalkeeper_per90_features`, but
    each match's events and lineups are loaded once, not twice. `app_data.py` needs both tables
    for every competition in the app's pool, so this is its path (~27% faster, measured
    2026-10-02).

    Args:
        competition_id (int): StatsBomb competition id.
        season_id (int): StatsBomb season id.
        min_minutes (float): minutes floor applied to both tables.

    Returns:
        tuple[pandas.DataFrame, pandas.DataFrame]: (outfield, goalkeepers), each exactly as the
            single-table builder returns it.
    """
    season_minutes, (outfield_actions, goalkeeper_actions) = _build_season_minutes_and_actions(
        competition_id, season_id, extract_player_match_actions, extract_goalkeeper_match_actions
    )
    return (
        _outfield_per90_table(season_minutes, outfield_actions, min_minutes),
        _goalkeeper_per90_table(season_minutes, goalkeeper_actions, min_minutes),
    )


def build_physical_per90_features(match_id, min_observed_minutes=30.0):
    """Derive per-90 physical output (distance, high-speed running, sprints) from
    SkillCorner broadcast tracking for one match.

    SkillCorner's open data does not populate speed/distance columns directly
    (`to_df()`'s `_s`/`_d` columns are entirely null) — they have to be derived
    from frame-to-frame position deltas. Positions are normalised (0-1), so
    they're rescaled to metres using the match's actual pitch dimensions before
    computing distance, and speed thresholds (19.8 km/h high-speed running,
    25.2 km/h sprinting) are standard sports-science broadcast-tracking cutoffs.

    Deltas are only computed between truly consecutive frames with valid
    positions for that player (frame_id gap of exactly 1) — broadcast tracking
    has visibility gaps (player off-camera), and naively diffing across a gap
    would register a teleport as an enormous, fictitious sprint.

    "Minutes" here means minutes *observed* by the broadcast camera, not
    necessarily minutes actually on the pitch — broadcast tracking only
    captures players when the camera frames them, so this systematically
    undercounts true playing time. That's a real limitation of broadcast
    (vs. full-pitch multi-camera) tracking data, not a bug.

    This also means the "_p90" extrapolation here is less trustworthy than
    the StatsBomb event-based per-90 metrics: scaling a short, possibly
    unrepresentative observed window up to a full 90 minutes assumes uniform
    intensity across the match, which doesn't hold if a player's tracked
    window happens to catch (or miss) a sprint-heavy phase of play. A
    default `min_observed_minutes=30` keeps the extrapolation factor to at
    most 3x; lowering it trades reliability for keeping more players in the
    output (e.g. at 10 observed minutes, one player's figures above were a
    9x extrapolation from a single short window — not a number to build a
    scouting decision on).

    Args:
        match_id (int): SkillCorner open data match id.
        min_observed_minutes (float): drop players tracked for less than this
            many minutes — too little data to extrapolate a per-90 rate from.

    Returns:
        pandas.DataFrame: one row per player, with `team`, `observed_minutes`,
            and per-90 total distance, high-speed running distance, sprint
            distance, and sprint count.
    """
    tracking = load_skillcorner_tracking(match_id=match_id)
    df = tracking.to_df()

    pitch_length = tracking.metadata.pitch_dimensions.pitch_length
    pitch_width = tracking.metadata.pitch_dimensions.pitch_width
    dt = 1 / tracking.metadata.frame_rate

    player_name_by_id = {}
    team_by_player_id = {}
    for team in tracking.metadata.teams:
        for player in team.players:
            player_name_by_id[player.player_id] = player.name
            team_by_player_id[player.player_id] = team.name

    frame_gap = df["frame_id"].diff()
    player_ids = sorted({
        col[:-2] for col in df.columns
        if col.endswith("_x") and not col.startswith("ball")
    })

    records = []
    for player_id in player_ids:
        x = df[f"{player_id}_x"] * pitch_length
        y = df[f"{player_id}_y"] * pitch_width
        valid = x.notna() & y.notna()

        observed_minutes = valid.sum() * dt / 60
        if observed_minutes < min_observed_minutes:
            continue

        valid_step = valid & valid.shift(1).fillna(False) & (frame_gap == 1)
        step_distance = np.sqrt(x.diff() ** 2 + y.diff() ** 2).where(valid_step, 0)
        speed_kmh = (step_distance / dt * 3.6).where(valid_step, np.nan)

        is_sprinting = (speed_kmh >= SPRINT_THRESHOLD_KMH).fillna(False)
        sprint_bouts = int((is_sprinting & ~is_sprinting.shift(1).fillna(False)).sum())

        scale = 90 / observed_minutes
        records.append({
            "player": player_name_by_id.get(player_id, player_id),
            "team": team_by_player_id.get(player_id),
            "observed_minutes": observed_minutes,
            "total_distance_m_p90": step_distance.sum() * scale,
            "high_speed_running_m_p90": step_distance[
                (speed_kmh >= HIGH_SPEED_RUNNING_THRESHOLD_KMH) & (speed_kmh < SPRINT_THRESHOLD_KMH)
            ].sum() * scale,
            "sprint_distance_m_p90": step_distance[speed_kmh >= SPRINT_THRESHOLD_KMH].sum() * scale,
            "sprint_count_p90": sprint_bouts * scale,
        })

    return pd.DataFrame(records)


PER90_FEATURE_COLUMNS = [f"{col}_p90" for col in ACTION_COLUMNS]
GK_PER90_FEATURE_COLUMNS = [f"{col}_p90" for col in GK_ACTION_COLUMNS]
