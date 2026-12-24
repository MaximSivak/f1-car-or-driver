"""Driver rating from qualifying gaps between teammates.

Each teammate pair in a season gives one equation:
    skill_a - skill_b = median gap_pct of A vs B
Drivers who changed teams link the pairs together, so a weighted least-squares
fit of all equations puts every connected driver on one scale.
Smaller skill_pct = faster driver.
"""

import numpy as np
import pandas as pd

MIN_DUELS_PER_PAIR = 5    # a pair-season needs at least this many qualifying duels
MIN_DUELS_TO_RANK = 30    # a driver needs at least this many duels in total to get a rank


def season_pairs(pairs):
    """One row per (year, driver_a, driver_b): median gap and number of duels n."""
    seasons = (
        pairs.groupby(["year", "driver_a", "driver_b"])["gap_pct"]
        .agg(median_gap="median", n="size")
        .reset_index()
    )
    kept = seasons[seasons["n"] >= MIN_DUELS_PER_PAIR]
    print(f"  driver-driver-season pairs: {len(seasons)}, with n >= {MIN_DUELS_PER_PAIR}: {len(kept)}")
    return kept


def largest_group(seasons):
    """Return the set of drivers in the biggest group connected through teammates."""
    neighbours = {}
    for a, b in zip(seasons["driver_a"], seasons["driver_b"]):
        neighbours.setdefault(a, set()).add(b)
        neighbours.setdefault(b, set()).add(a)

    # Walk from each driver not seen yet and collect everyone reachable: one group.
    seen = set()
    groups = []
    for start in neighbours:
        if start in seen:
            continue
        group = set()
        to_visit = [start]
        while to_visit:
            driver = to_visit.pop()
            if driver in group:
                continue
            group.add(driver)
            to_visit.extend(neighbours[driver] - group)
        seen |= group
        groups.append(group)

    main = max(groups, key=len)
    print(f"  drivers in pairs: {len(neighbours)}, in the main group: {len(main)}, "
          f"outside it (not rated): {len(neighbours) - len(main)}")
    return main


def solve(seasons, drivers):
    """Weighted least squares: one row per pair, skill_a - skill_b = median_gap, weight n."""
    column = {driver: i for i, driver in enumerate(drivers)}
    A = np.zeros((len(seasons), len(drivers)))
    y = seasons["median_gap"].to_numpy()
    for row, (a, b) in enumerate(zip(seasons["driver_a"], seasons["driver_b"])):
        A[row, column[a]] = 1
        A[row, column[b]] = -1

    # Weight n: multiply each row and its answer by sqrt(n), so the squared error counts n times.
    w = np.sqrt(seasons["n"].to_numpy())
    skill, *_ = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)
    return skill


def compute_rating(pairs):
    """pairs: DataFrame with year, driver_a, driver_b, gap_pct (one row per qualifying).
    Returns DataFrame driver_id, skill_pct, duels, rank."""
    seasons = season_pairs(pairs)
    main = largest_group(seasons)
    seasons = seasons[seasons["driver_a"].isin(main) & seasons["driver_b"].isin(main)]
    print(f"  pairs used in the fit (both drivers in the main group): {len(seasons)}")

    drivers = sorted(main)
    rating = pd.DataFrame({"driver_id": drivers, "skill_pct": solve(seasons, drivers)})

    # duels = all qualifying duels of the driver, as driver A or as driver B.
    duels = pd.concat([
        seasons[["driver_a", "n"]].rename(columns={"driver_a": "driver_id"}),
        seasons[["driver_b", "n"]].rename(columns={"driver_b": "driver_id"}),
    ]).groupby("driver_id")["n"].sum()
    rating["duels"] = rating["driver_id"].map(duels)

    # The scale has no natural zero: shift it so the average ranked driver is 0.
    ranked = rating["duels"] >= MIN_DUELS_TO_RANK
    rating["skill_pct"] -= rating.loc[ranked, "skill_pct"].mean()

    rating["rank"] = rating.loc[ranked, "skill_pct"].rank(method="first").astype("Int64")
    print(f"  ranked drivers (duels >= {MIN_DUELS_TO_RANK}): {ranked.sum()}")
    return rating.sort_values(["rank", "skill_pct"])
