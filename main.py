#!/usr/bin/env python3
"""Undervisited Radar: rank under-visited games likeliest to break out.

Reads snapshot JSON files (<id>.in) from MAKEFUN_INPUT_DIR and writes
<id>.out files containing {"ranked": [...]} to MAKEFUN_OUTPUT_DIR.
Standard library only. Deterministic.
"""

import json
import math
import os
import shutil
import statistics
import sys

WEIGHTS = [
    0.9936, 0.0681, 0.9031, 0.3312, 0.0738, -0.4408, 0.2089,
    -0.5146, -0.2865, 0.4752, -0.1743, -0.2306, 0.2315,
]
DRIFT_COEF = 0.6349
DRIFT_GATE = 0.8707
TOP_GATE = 11.4103
SCORE_CUTOFF = 4.1226
MAX_PICKS = 10
VISIT_LIMIT = 25000
TARGET_VISITS = 100000


def clear_output_dir(path):
    """Remove the contents of the output dir entry by entry.

    The directory itself is a mount point and must never be deleted.
    """
    if not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)
        return
    for name in os.listdir(path):
        entry = os.path.join(path, name)
        if os.path.isdir(entry) and not os.path.islink(entry):
            shutil.rmtree(entry)
        else:
            os.remove(entry)


def mean(values):
    if not values:
        return 0.0
    return sum(values) / len(values)


def compute_drift(games):
    """Median recent-vs-earlier daily-visits ratio for established games."""
    ratios = []
    for game in games:
        visits = game.get("visits", 0) or 0
        if visits < VISIT_LIMIT:
            continue
        daily = game.get("daily_visits") or []
        if not daily:
            continue
        half = len(daily) // 2
        if half == 0:
            continue
        first_mean = mean(daily[:half])
        if first_mean <= 0:
            continue
        second_mean = mean(daily[half:])
        ratios.append(second_mean / first_mean)
    if not ratios:
        return 1.0
    return float(statistics.median(ratios))


def log_slope(daily):
    """Least-squares slope of log(v+1) over the active stretch of days."""
    start = None
    for idx, value in enumerate(daily):
        if value != 0:
            start = idx
            break
    if start is None:
        active = [0]
    else:
        active = daily[start:]
    if len(active) < 2:
        return 0.0
    ys = [math.log(v + 1) for v in active]
    n = len(ys)
    x_mean = (n - 1) / 2.0
    y_mean = sum(ys) / n
    num = 0.0
    den = 0.0
    for i, y in enumerate(ys):
        dx = i - x_mean
        num += dx * (y - y_mean)
        den += dx * dx
    if den == 0:
        return 0.0
    slope = num / den
    if slope < -0.35:
        return -0.35
    if slope > 0.35:
        return 0.35
    return slope


def score_game(game, drift):
    visits = game.get("visits", 0) or 0
    favorites = game.get("favorites", 0) or 0
    avg_session = game.get("avg_session_min", 0) or 0
    days_since = game.get("days_since_release", 0) or 0
    daily = list(game.get("daily_visits") or [])

    if daily:
        level1 = daily[-1]
        level3 = mean(daily[-3:])
    else:
        level1 = 0
        level3 = 0.0

    slope = log_slope(daily)

    half = len(daily) // 2
    g7 = math.log((sum(daily[half:]) + 7) / (sum(daily[:half]) + 7))

    fav_ratio = (favorites / visits) if visits else 0.0
    spike = (max(daily) / level3) if (daily and level3 != 0) else 1.0
    young = 1.0 if days_since <= 4 else 0.0

    ratio_1_3 = (level1 / level3) if level3 > 0 else 1.0
    features = [
        math.log1p(level1),
        math.log1p(level3),
        slope * 10,
        fav_ratio * 10,
        avg_session / 10,
        math.log1p(visits),
        math.log1p(days_since),
        g7 * 3,
        min(spike, 5.0),
        young,
        young * math.log1p(level1) * 0.3,
        ratio_1_3,
        slope * math.log1p(level1),
    ]
    score = sum(w * f for w, f in zip(WEIGHTS, features))
    score += DRIFT_COEF * drift
    return score


def rank_snapshot(snapshot):
    games = snapshot.get("games") or []
    drift = compute_drift(games)
    candidates = []
    for game in games:
        visits = game.get("visits", 0) or 0
        if visits >= VISIT_LIMIT:
            continue
        game_id = game.get("id")
        if game_id is None:
            continue
        candidates.append((score_game(game, drift), str(game_id)))
    candidates.sort(key=lambda item: (-item[0], item[1]))

    if drift < DRIFT_GATE and (
        not candidates or candidates[0][0] < TOP_GATE
    ):
        return []
    ranked = [
        game_id for score, game_id in candidates if score >= SCORE_CUTOFF
    ]
    return ranked[:MAX_PICKS]


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    clear_output_dir(output_dir)
    if not os.path.isdir(input_dir):
        return 0
    for name in sorted(os.listdir(input_dir)):
        if not name.endswith(".in"):
            continue
        snap_id = name[:-3]
        in_path = os.path.join(input_dir, name)
        with open(in_path, "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        ranked = rank_snapshot(snapshot)
        out_path = os.path.join(output_dir, snap_id + ".out")
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump({"ranked": ranked}, fh)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
