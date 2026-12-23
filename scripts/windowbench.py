"""Count Android presentations in predeclared windows and compare simulation speed."""
import argparse
import csv
import json
import math
from bisect import bisect_left, bisect_right
from pathlib import Path

from framebench import load_times, summarize, NS


def fixed_window(path, start, duration=60, target=60):
    """Use whole device uptime seconds. Require timing evidence at both edges."""
    if start < 0 or duration <= 0 or target <= 0:
        raise ValueError("use a nonnegative start, positive duration and positive target")
    times = load_times(path)
    left, right = start * NS, (start + duration) * NS
    if not times or times[0] > left or times[-1] < right:
        raise ValueError("capture must span both edges of the requested window")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        table = csv.DictReader(stream)
        if "segment" in (table.fieldnames or []) and "present_ns" in table.fieldnames:
            segments = [row["segment"] for row in table]
            # Require one continuous recording from the last presentation on or
            # before the left edge through the first one on or after the right.
            labels = set(segments[bisect_right(times, left)-1:bisect_left(times, right)+1])
            if len(labels) != 1 or not all(s and s.strip() for s in labels):
                raise ValueError("missing samples or a segment change inside the window")
    visible = [t for t in times if left <= t < right]
    # Include any gap straddling a boundary and clip it to the measured period.
    # Retain the original timestamps so a reviewer can align them with a trace.
    i, j = bisect_right(times, left)-1, bisect_left(times, right)
    span, a, b = max(((min(right, b) - max(left, a), a, b)
                     for a, b in zip(times[i:j], times[i+1:j+1])), key=lambda row: row[0])
    bins = [0] * duration
    for t in visible:
        bins[(t-left)//NS] += 1
    longest = current = 0
    for count in bins:
        current = current + 1 if count >= target else 0
        longest = max(longest, current)
    return dict(start_uptime_s=start, seconds=duration, target=target,
                presents=len(visible), fixed_fps=len(visible)/duration,
                presents_per_second=bins, seconds_at_target=sum(n >= target for n in bins),
                longest_run_at_target_s=longest,
                largest_gap_in_window=dict(ms=span/1e6, start_ns=a, end_ns=b,
                                           crosses_edge=a < left or b > right),
                intervals=summarize(visible,target) if len(visible)>=3 else None)


def pace(game_delta, wall_delta, reference_game_delta, reference_wall_delta):
    if not all(math.isfinite(x) and x > 0 for x in
               (game_delta,wall_delta,reference_game_delta,reference_wall_delta)):
        raise ValueError("all four elapsed durations must be positive finite seconds")
    rate, reference = game_delta/wall_delta, reference_game_delta/reference_wall_delta
    return dict(game_seconds_per_wall_second=rate,
                reference_game_seconds_per_wall_second=reference,
                relative_pace=rate/reference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_subparsers(dest="action",required=True)
    window = mode.add_parser("window",help="analyze a bracketed device uptime interval")
    window.add_argument("trace",type=Path)
    window.add_argument("start",type=int,help="device uptime seconds")
    window.add_argument("--seconds",type=int,default=60)
    window.add_argument("--target",type=int,default=60)
    compare = mode.add_parser("pace",help="compare an observed clock against a reference")
    for field in ("game_elapsed","wall_elapsed","reference_game_elapsed","reference_wall_elapsed"):
        compare.add_argument(field,type=float,help="elapsed seconds")
    a = parser.parse_args()
    try:
        if a.action=="window":
            result = fixed_window(a.trace,a.start,a.seconds,a.target)
        else:
            result = pace(a.game_elapsed,a.wall_elapsed,a.reference_game_elapsed,a.reference_wall_elapsed)
    except (OSError,ValueError) as err:
        parser.error(str(err))
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
