"""Player similarity (Module B): league normalisation, clustering, and the "players like X" lookup.

It starts from the per-90 tables, built from raw events by `src/per90.py` (pandas) or by the dbt
marts (`src/warehouse_tables.py`), and adds what comes after: the feature set per provider and
position, league-adjusted percentiles, scaling and K-means, nearest neighbours, PCA.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.per90 import (
    ACTION_COLUMNS, GK_ACTION_COLUMNS, GK_PER90_FEATURE_COLUMNS, OUTFIELD_GROUPS, PER90_FEATURE_COLUMNS,
)
from src.wyscout import (
    WY_ACTION_COLUMNS, WY_GK_ACTION_COLUMNS, WY_GK_PER90_FEATURE_COLUMNS, WY_PER90_FEATURE_COLUMNS,
)

# K-means K per position group: kept at 4 against the silhouette score's preferred K=2, because
# four archetypes per position read better than two (notebook 03 has the elbow/silhouette curves).
CLUSTER_K = 4


# Cross-league-normalised counterparts (see `normalize_within_competition` below) — the feature
# space clustering/`find_similar_players` actually use for the app's multi-competition pool.
LEAGUE_Z_SUFFIX = "_lz"
PER90_LEAGUE_Z_COLUMNS = [f"{col}{LEAGUE_Z_SUFFIX}" for col in PER90_FEATURE_COLUMNS]
# Each provider's players are described by their own stat list (`src/wyscout.py` says why the
# Wyscout one is shorter), so every "which columns" question is asked per (provider, position).
FEATURE_SETS = {
    ("statsbomb", False): (ACTION_COLUMNS, PER90_FEATURE_COLUMNS),
    ("statsbomb", True): (GK_ACTION_COLUMNS, GK_PER90_FEATURE_COLUMNS),
    ("wyscout", False): (WY_ACTION_COLUMNS, WY_PER90_FEATURE_COLUMNS),
    ("wyscout", True): (WY_GK_ACTION_COLUMNS, WY_GK_PER90_FEATURE_COLUMNS),
}


def feature_columns_for(position_group, provider="statsbomb"):
    """The column sets one position group is described by: `(raw totals, per-90 rates,
    league-normalised rates)`.

    Goalkeepers use a feature set disjoint from the three outfield groups, and Wyscout players a
    shorter one than StatsBomb players (no pressures, blocks, claims or punches), so every caller
    that handles "any player" branches here instead of hard-coding a column list.

    Args:
        position_group (str): "Defender", "Midfielder", "Forward" or "Goalkeeper".
        provider (str): "statsbomb" or "wyscout", the row's `provider`.

    Returns:
        tuple[list[str], list[str], list[str]]: action, `_p90` and `_lz` columns, index-aligned.
    """
    actions, per90 = FEATURE_SETS[(provider, position_group == "Goalkeeper")]
    return actions, per90, [f"{col}{LEAGUE_Z_SUFFIX}" for col in per90]


def provider_of(row):
    """A pool row's data provider; rows built before Phase 4e carry no column and are StatsBomb."""
    provider = row.get("provider")
    return provider if isinstance(provider, str) else "statsbomb"

# Stats where a *smaller* raw value is the better outcome (currently just a goalkeeper conceding
# fewer goals — every outfield ACTION_COLUMNS stat is "more is better"). A plain
# `rank(pct=True)` on the raw column would put the leakiest keepers at the top of a percentile
# chart, which reads as "best" when it means the opposite — see `goodness_percentiles` below,
# added 2026-07-14 after the app's percentile displays were found to have exactly this bug live.
LOWER_IS_BETTER_STATS = {"goals_conceded_p90"}


def goodness_percentiles(percentiles):
    """Flip `LOWER_IS_BETTER_STATS` columns so a bigger percentile always means "better than
    peers," not just "bigger raw number" — the direction fix behind every percentile display in
    the app (signature stat cards, the per-90 percentile chart, the Compare players table).

    Args:
        percentiles (pandas.Series or pandas.DataFrame): raw `rank(pct=True)` output — a Series
            of one player's percentiles (index = stat columns) or a DataFrame with one column
            per stat across a whole pool.

    Returns:
        Same type and shape as `percentiles`, with every `LOWER_IS_BETTER_STATS` entry replaced
        by `1 - value` (so 100th percentile still means "best," now for every stat) and every
        other column unchanged.
    """
    adjusted = percentiles.copy()
    columns = adjusted.index if isinstance(adjusted, pd.Series) else adjusted.columns
    for stat in LOWER_IS_BETTER_STATS & set(columns):
        adjusted[stat] = 1 - adjusted[stat]
    return adjusted


def league_adjusted_percentiles(features, per90_columns):
    """Every player's percentile on every stat, ranked by standing within their own league
    rather than by the raw per-90 rate. 1.0 is always the best in the group.

    Ranking raw rates pooled across nine leagues mixes league tempo into "top 10%": men's
    midfielders make ~9.6 progressive passes per 90 to women's ~8.1, and keepers' save % ranges
    from 66.7% (WSL) to 71.2% (PL) by league median. Ranking the league-normalised `_lz` value
    asks "how far above their own league's average", the same question clustering and the
    lookalike lists already ask. Measured on 2026-10-06, the switch moves a percentile by ~6
    points on average and up to ~50 (ML_LEARNING_LOG.md). The rate a reader sees stays the raw
    per-90 one.

    Lower-is-better stats are ranked in reverse instead of flipped with `1 - pct`, so the best
    keeper on goals conceded scores 1.0 rather than one rank short of it. `save_pct`, a ratio
    with no `_lz` column, is ranked on its z-score within each league when present.

    Args:
        features (pandas.DataFrame): one position group of the app pool, with `competition` and
            the `_lz` column of every entry in `per90_columns`; optionally `save_pct`.
        per90_columns (list[str]): the `_p90` stats to rank, e.g. `PER90_FEATURE_COLUMNS`.

    Returns:
        pandas.DataFrame: one column per `per90_columns` entry (plus `save_pct` when the group
            has it), same index as `features`, values in (0, 1].
    """
    standing = features[[f"{col}{LEAGUE_Z_SUFFIX}" for col in per90_columns]].set_axis(
        per90_columns, axis=1
    )
    if "save_pct" in features.columns and features["save_pct"].notna().any():
        standing = standing.assign(
            save_pct=normalize_within_competition(features, ["save_pct"])[f"save_pct{LEAGUE_Z_SUFFIX}"]
        )
    return pd.DataFrame({
        col: standing[col].rank(pct=True, ascending=col not in LOWER_IS_BETTER_STATS)
        for col in standing.columns
    })


def scale_features(features, feature_columns=PER90_FEATURE_COLUMNS):
    """Standardise features to mean 0, std 1 before clustering.

    K-means measures similarity as Euclidean distance, so any feature with a
    naturally larger numeric range will dominate that distance regardless of
    its actual football relevance — `progressive_passes_p90` (tens) would
    swamp `non_penalty_goals_p90` (usually well under 1) purely because of
    units, not because progressive passing matters more. None of the S2-S4
    xG models needed this: logistic regression and gradient boosting are
    scale-invariant (or close enough) because they fit a coefficient/split
    per feature rather than comparing features directly to each other.

    Args:
        features (pandas.DataFrame): per-player feature table.
        feature_columns (list[str]): columns to scale and cluster on.

    Returns:
        tuple[pandas.DataFrame, sklearn.preprocessing.StandardScaler]: the
            scaled feature matrix (same index as `features`) and the fitted
            scaler (kept in case new players need to be projected later).
    """
    scaler = StandardScaler()
    scaled = scaler.fit_transform(features[feature_columns])
    return pd.DataFrame(scaled, columns=feature_columns, index=features.index), scaler


def normalize_within_competition(features, feature_columns, group_columns=("competition",)):
    """League-adjust per-90 features by z-scoring each one within its own competition.

    The app's similarity pool spans nine competitions of very different competitiveness (PL
    2015/16 down to the women's leagues of 2023/24) — `scale_features` alone standardises against the *pooled*
    mean/std across all of them, so a per-90 rate is compared raw across leagues (Phase 4b's
    original open item, see MODULES.md/DATA.md). There is no external league-strength rating in
    this project's data (no scraped competitiveness index, see DATA.md's SofaScore/FlashScore
    note) to weight leagues by, so the honest, data-only fix is a **relative** one: express each
    player's rate as "how many standard deviations above/below this competition's own average,"
    not the pooled multi-league average. A player's standing *within their own league* is now
    what clustering/distance compares across leagues, instead of the raw rate itself — this
    corrects for a league being systematically higher- or lower-tempo than another, but it is
    still an approximation (it assumes each league's *distribution shape* is comparable, not
    that the leagues are equally competitive) — stated plainly, not oversold as a full fix.

    Args:
        features (pandas.DataFrame): per-player feature table, must contain every column in
            `group_columns` (typically just `competition`) plus `feature_columns`. Usually
            already filtered to one `position_group`, since z-scoring is only meaningful
            within a group where the raw features mean the same thing.
        feature_columns (list[str]): raw per-90 columns to normalise.
        group_columns (tuple[str]): columns defining the league-normalisation group. Just
            `competition` by default — callers typically already filter by `position_group`
            first (see `app_data.py`'s `_cluster_position_groups`), so grouping only by
            competition normalises within "this league's players in this position group."

    Returns:
        pandas.DataFrame: one `<col>_lz` column per entry in `feature_columns`, same index as
            `features`. A competition group with a single player (or zero variance on a
            feature) has an undefined z-score (0/0) — filled with 0.0, i.e. "no relative signal
            available," rather than propagating NaN into clustering/distance.
    """
    group_columns = list(group_columns)
    grouped = features.groupby(group_columns)[feature_columns]
    means = grouped.transform("mean")
    stds = grouped.transform("std").replace(0.0, np.nan)
    z = (features[feature_columns] - means) / stds
    return z.fillna(0.0).add_suffix(LEAGUE_Z_SUFFIX)


def compute_elbow_scores(X_scaled, k_range=range(2, 11)):
    """Fit K-means across a range of K and return inertia for each.

    Inertia (within-cluster sum of squared distances) always decreases as K
    grows — the elbow method looks for where it stops decreasing sharply,
    trading off "clusters are tight" against "we haven't just made one
    cluster per player." There's no single correct K here, unlike a
    classification metric such as ROC-AUC; this is read by eye.

    Args:
        X_scaled (pandas.DataFrame): output of `scale_features`.
        k_range (range): candidate values of K to try.

    Returns:
        pandas.Series: inertia indexed by K.
    """
    inertias = {}
    for k in k_range:
        kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
        kmeans.fit(X_scaled)
        inertias[k] = kmeans.inertia_
    return pd.Series(inertias)


def compute_silhouette_scores(X_scaled, k_range=range(2, 11), random_state=42):
    """Fit K-means across a range of K and return the silhouette score for each.

    Complementary to `compute_elbow_scores`. Inertia *always* falls as K rises,
    so the elbow method has no internal optimum — you eyeball where the curve
    bends, which is subjective. The silhouette score instead measures how well
    each point sits in its cluster: for a point, `a` is its mean distance to the
    other points in its own cluster (cohesion) and `b` is its mean distance to
    the points of the nearest *other* cluster (separation); its silhouette is
    `(b - a) / max(a, b)`, averaged over all points. It ranges -1 to 1 (higher =
    tighter, better-separated clusters; near 0 = points sit on cluster borders;
    negative = points likely in the wrong cluster) and, crucially, does NOT
    increase monotonically with K — so unlike inertia it can be *maximised* to
    suggest a K, a quantitative second opinion on the by-eye elbow read.

    It's still only a heuristic: it rewards convex, roughly equal-sized, well-
    separated blobs, and real play-style data is none of those cleanly — so it
    informs the K choice alongside the elbow curve and football sense, it doesn't
    settle it on its own.

    Args:
        X_scaled (pandas.DataFrame): output of `scale_features`.
        k_range (range): candidate values of K. Must be >= 2 — the silhouette
            score is undefined for a single cluster (no "other cluster" for `b`).
        random_state (int): seed for K-means' centroid initialisation.

    Returns:
        pandas.Series: silhouette score indexed by K.
    """
    scores = {}
    for k in k_range:
        kmeans = KMeans(n_clusters=k, random_state=random_state, n_init=10)
        labels = kmeans.fit_predict(X_scaled)
        scores[k] = silhouette_score(X_scaled, labels)
    return pd.Series(scores)


def fit_kmeans(X_scaled, n_clusters, random_state=42):
    """Fit K-means and return the model plus a cluster label per row.

    Args:
        X_scaled (pandas.DataFrame): output of `scale_features`.
        n_clusters (int): K, typically chosen from the elbow curve.
        random_state (int): seed for reproducibility (K-means' starting
            centroids are random, so results can shift run to run otherwise).

    Returns:
        tuple[sklearn.cluster.KMeans, numpy.ndarray]: fitted model and the
            cluster label assigned to each row of `X_scaled`.
    """
    kmeans = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
    labels = kmeans.fit_predict(X_scaled)
    return kmeans, labels


def profile_clusters(features, feature_columns, cluster_labels):
    """Describe each cluster by how far its average feature values sit from the
    overall population average, in standard deviations (z-scores).

    There's no ground-truth label to check a cluster against — "is this
    cluster good" isn't a question with a clean metric the way ROC-AUC
    answers it for the xG model. This is the practical substitute: a
    cluster whose `non_penalty_goals_p90` z-score is +1.8 and whose
    `tackles_p90` z-score is -0.9 can be read directly as "a goalscoring,
    defensively-light cluster" — i.e. how a human decides whether the
    grouping makes football sense.

    Args:
        features (pandas.DataFrame): per-player feature table.
        feature_columns (list[str]): columns the clustering was run on.
        cluster_labels (numpy.ndarray): output of `fit_kmeans`.

    Returns:
        pandas.DataFrame: one row per cluster, one column per feature,
            values are z-scores of the cluster mean vs. the population mean.
    """
    labelled = features[feature_columns].copy()
    labelled["cluster"] = cluster_labels
    cluster_means = labelled.groupby("cluster")[feature_columns].mean()
    population_mean = features[feature_columns].mean()
    population_std = features[feature_columns].std()
    return (cluster_means - population_mean) / population_std


def rank_matches(features, feature_columns, player, team, within_position_group=True):
    """Every other player, nearest first, by Euclidean distance to one player in standardised
    `feature_columns` space: the full list `find_similar_players` takes its top `n` from.

    Kept whole, not cut to a top n, so a caller can filter it without changing the space: the
    app's men's and women's lookalike lists are this one ranking split by game, and Compare
    reads one player's place on another's list. Re-ranking a filtered pool instead would
    re-standardise on a different population and move every distance.

    Args:
        features (pandas.DataFrame): per-player feature table with `player`, `team`,
            `position_group` and `feature_columns`.
        feature_columns (list[str]): columns to compute distance on.
        player (str): the player whose list this is.
        team (str): that player's team (names aren't unique across teams).
        within_position_group (bool): rank only the player's own position group (the default,
            and what position-relative features like `_lz` need) or every row of `features`.

    Returns:
        pandas.DataFrame: every ranked row except the player, all of its columns plus
            `distance`, nearest first, indexed 0..n-1.
    """
    target = features[(features["player"] == player) & (features["team"] == team)]
    if target.empty:
        raise ValueError(f"No player found matching player={player!r}, team={team!r}")

    subset = features
    if within_position_group:
        subset = features[features["position_group"] == target["position_group"].iloc[0]]
    subset = subset.reset_index(drop=True)
    X_scaled, _ = scale_features(subset, feature_columns)
    target_idx = subset.index[(subset["player"] == player) & (subset["team"] == team)][0]

    distances = np.linalg.norm(X_scaled.values - X_scaled.loc[target_idx].values, axis=1)
    ranked = subset.assign(distance=distances)
    return ranked[ranked.index != target_idx].sort_values("distance").reset_index(drop=True)


@dataclass(frozen=True)
class PairCloseness:
    """How alike two players are: one's place on the other's closest-matches list.

    Attributes:
        rank (int): 1 = the closest match. The better (smaller) of the two directions.
        from_a (bool): True if `rank` is B's place on A's list, False if A's place on B's.
        list_size (int): how many players that list ranks.
        list_gender (str): the game ("male"/"female") that list is drawn from.
        list_position (str): a position group, or "Outfield" when the two players' groups differ.
        standing_a (pandas.Series): A's standing per stat, in league standard deviations, in the
            space the rank was measured in (index = the `_p90` columns).
        standing_b (pandas.Series): the same for B.
    """

    rank: int
    from_a: bool
    list_size: int
    list_gender: str
    list_position: str
    standing_a: pd.Series
    standing_b: pd.Series


def pair_closeness(features, player_a, player_b):
    """Rank how close two players are, in the space their positions allow.

    Same position group: the lookalike space (`_lz` columns, exactly `find_similar_players`'),
    so Compare agrees with the player page's lists. Two outfielders from different groups: each
    stat z-scored within its league across *all* outfielders instead, because `_lz` is
    position-relative. It's z-scored within competition *and* position group, so an average
    forward and an average midfielder both sit at zero there and would look identical.

    Closeness is a rank, not a distance cutoff. Stars sit in sparse corners of the space, so
    measured on 2026-10-06 a fixed cutoff called Benzema's 5th-closest match "different". Each
    player is ranked on the other's list within the *other's* game, mirroring the app's
    separate men's and women's lookalike lists, and the better of the two directions is kept
    (as close as either one's list says).

    Args:
        features (pandas.DataFrame): the app pool, with `player`, `team`, `position_group`,
            `competition`, `gender`, the raw `_p90` columns and their `_lz` counterparts.
        player_a (tuple[str, str]): (player, team).
        player_b (tuple[str, str]): (player, team).

    Returns:
        PairCloseness

    Raises:
        ValueError: a goalkeeper paired with an outfielder (no stats in common), two players from
            different data providers (same stat names, different definitions; see
            `src/wyscout.py`), or an unknown player.
    """
    rows = [features[(features["player"] == p) & (features["team"] == t)] for p, t in (player_a, player_b)]
    if any(row.empty for row in rows):
        raise ValueError(f"Unknown player in {player_a!r}, {player_b!r}")
    row_a, row_b = (row.iloc[0] for row in rows)
    group_a, group_b = row_a["position_group"], row_b["position_group"]
    if (group_a == "Goalkeeper") != (group_b == "Goalkeeper"):
        raise ValueError("A goalkeeper and an outfielder share no stats to compare.")
    provider = provider_of(row_a)
    if provider != provider_of(row_b):
        raise ValueError("Players from different data providers have no stats measured the same way.")
    if "provider" in features.columns:
        features = features[features["provider"].fillna("statsbomb") == provider]

    _, per90_columns, _ = feature_columns_for(group_a, provider)
    if group_a == group_b:
        pool = features[features["position_group"] == group_a]
        standing = pool[[f"{col}{LEAGUE_Z_SUFFIX}" for col in per90_columns]]
        list_position = group_a
    else:
        pool = features[features["position_group"].isin(OUTFIELD_GROUPS)]
        standing = normalize_within_competition(pool, per90_columns)
        list_position = "Outfield"
    standing = standing.set_axis(per90_columns, axis=1)
    space_columns = [f"{col}_space" for col in per90_columns]
    pool = pool[["player", "team", "position_group", "gender"]].join(
        standing.set_axis(space_columns, axis=1)
    )

    def place_on_list(owner, other_row):
        """Where `other_row` ranks in `owner`'s lookalike list (same game only), and the list length."""
        ranked = rank_matches(pool, space_columns, *owner, within_position_group=False)
        same_game = ranked[ranked["gender"] == other_row["gender"]].reset_index(drop=True)
        hit = same_game.index[(same_game["player"] == other_row["player"]) & (same_game["team"] == other_row["team"])]
        return int(hit[0]) + 1, len(same_game)

    rank_b, size_b = place_on_list(player_a, row_b)
    rank_a, size_a = place_on_list(player_b, row_a)
    from_a = rank_b <= rank_a
    return PairCloseness(
        rank=rank_b if from_a else rank_a,
        from_a=from_a,
        list_size=size_b if from_a else size_a,
        list_gender=row_b["gender"] if from_a else row_a["gender"],
        list_position=list_position,
        standing_a=standing.loc[row_a.name],
        standing_b=standing.loc[row_b.name],
    )


def find_similar_players(features, feature_columns, player, team, n=5):
    """Find the `n` most similar players to a given player, by Euclidean distance
    in standardised feature space, restricted to the player's own position group.

    Restricting to the same position group (rather than all outfield players) is
    the same reasoning as the clustering itself (S6): comparing a forward's
    distance to a center-back's would mostly just measure "is this a forward",
    not which forward plays a similar role. K-means cluster membership isn't used
    here directly — raw distance gives a continuous ranking ("most to least
    similar") rather than the coarser in-cluster/out-of-cluster split clustering
    gives, which is the more useful shape for a "players like X" lookup.

    Args:
        features (pandas.DataFrame): per-player feature table, must contain
            `player`, `team`, `position_group`, and `feature_columns`.
        feature_columns (list[str]): columns to compute similarity on.
        player (str): name of the player to find matches for.
        team (str): that player's team, needed since player names aren't
            guaranteed unique across teams.
        n (int): number of similar players to return.

    Returns:
        pandas.DataFrame: the `n` nearest players (excluding the player
            themselves), sorted by ascending distance, with a `distance` column.
    """
    result = rank_matches(features, feature_columns, player, team)

    keep_columns = ["player", "team", "position_group", "distance"] + feature_columns
    if "competition" in features.columns:
        # Optional provenance column (present on the app's multi-competition pool, absent on
        # single-dataset callers like the notebooks/pipeline) — passed through when it exists
        # rather than assumed, so a "similar player" result can show it came from a different
        # league without requiring every caller of this function to carry the column.
        keep_columns = ["player", "team", "position_group", "competition", "distance"] + feature_columns
    return result[keep_columns].head(n).reset_index(drop=True)


def run_pca(X_scaled, n_components=2, random_state=42):
    """Reduce scaled features to a small number of components for plotting.

    Args:
        X_scaled (pandas.DataFrame): output of `scale_features`.
        n_components (int): number of components to keep (2 for a scatter plot).
        random_state (int): seed for reproducibility.

    Returns:
        tuple[numpy.ndarray, sklearn.decomposition.PCA]: the projected
            components and the fitted PCA object (`.explained_variance_ratio_`
            shows how much signal survives the reduction to 2D — this is the
            tradeoff PCA makes: easier to plot, but each axis is a blend of
            the original features and loses their individual interpretability).
    """
    pca = PCA(n_components=n_components, random_state=random_state)
    components = pca.fit_transform(X_scaled)
    return components, pca
