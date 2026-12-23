"""Measure Android layer presentation intervals, independently of any game runtime."""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
from pathlib import Path
import shlex
import shutil
import statistics
import subprocess
import sys
import time

MAX_NS = 2**63 - 1
NS = 1_000_000_000


def sf_times(lines):
    """Read one layer's actual presents. Ignore the period, unset and pending slots."""
    values = set()
    for number, line in enumerate(lines, 1):
        fields = line.split()
        if not fields or (len(fields) == 1 and fields[0].isdecimal()):
            continue
        if len(fields) != 3:
            raise ValueError(f"line {number}: expected three SurfaceFlinger columns")
        try:
            _, actual, _ = map(int, fields)
        except ValueError as exc:
            raise ValueError(f"line {number}: invalid SurfaceFlinger row") from exc
        if 0 < actual < MAX_NS:
            values.add(actual)
    return sorted(values)


def load_times(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        first = stream.readline()
        stream.seek(0)
        if "present_ns" not in first:
            return sf_times(stream)
        times = []
        for number, row in enumerate(csv.DictReader(stream), 2):
            try:
                stamp = int(row["present_ns"])
            except (TypeError, KeyError, ValueError) as exc:
                raise ValueError(f"line {number}: invalid present_ns") from exc
            if not 0 < stamp < MAX_NS or (times and stamp <= times[-1]):
                raise ValueError(f"line {number}: expected increasing, valid present_ns")
            times.append(stamp)
        return times


def summarize(times, target, watts=None):
    if len(times) < 3:
        raise ValueError("need at least three presentation timestamps")
    if not math.isfinite(target) or target <= 0:
        raise ValueError("target FPS must be positive and finite")
    if watts is not None and (not math.isfinite(watts) or watts <= 0):
        raise ValueError("average watts must be positive and finite")
    intervals = [(b - a) / 1e6 for a, b in zip(times, times[1:])]
    ordered = sorted(intervals)
    if ordered[0] <= 0:
        raise ValueError("presentation timestamps must strictly increase")
    n = len(ordered)
    seconds = (times[-1] - times[0]) / NS
    fps = n / seconds
    period = 1000 / target
    p99 = ordered[math.ceil(0.99 * n) - 1]
    worst = intervals.index(ordered[-1])
    result = {
        "intervals": n,
        "duration_s": seconds,
        "target_fps": target,
        "average_fps": fps,
        "median_ms": statistics.median(ordered),
        "p95_ms": ordered[math.ceil(0.95 * n) - 1],
        "p99_ms": p99,
        "p99_equivalent_fps": 1000 / p99,
        "slowest_1pct_fps": 1000 / statistics.mean(ordered[-math.ceil(n / 100):]),
        "worst_ms": ordered[-1],
        "worst_at_s": (times[worst] - times[0]) / NS,
        "worst_start_ns": times[worst],
        "worst_end_ns": times[worst + 1],
        "over_1_5_periods_pct": 100 * sum(t > 1.5 * period for t in intervals) / n,
        "over_50ms": sum(t > 50 for t in intervals),
        "over_100ms": sum(t > 100 for t in intervals),
        "gaps_ge_1s": sum(t >= 1000 for t in intervals),
    }
    if watts is not None:
        result["average_watts"] = watts
        result["millijoules_per_interval"] = 1000 * watts / fps
    return result


def join_snapshot(records, snapshot):
    """An overlapping window is required so lost samples cannot look like hitches."""
    if not snapshot or records[-1] not in snapshot:
        raise ValueError("lost capture overlap, layer changed or history unavailable. "
                         "No file written. Try a shorter poll period or a system trace.")
    records.extend(t for t in snapshot if t > records[-1])


def adb_reader(adb_path, serial):
    exe = adb_path or shutil.which("adb")
    if not exe and os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        default = Path(os.environ["LOCALAPPDATA"]) / "Android/Sdk/platform-tools/adb.exe"
        if default.is_file():
            exe = str(default)
    if not exe:
        raise ValueError("adb not found. Use --adb with the platform-tools adb path")
    base = [exe] + (["-s", serial] if serial else [])

    def read(option):
        proc = subprocess.run(base + ["shell", "dumpsys SurfaceFlinger " + option],
                              capture_output=True, text=True, timeout=10,
                              encoding="utf-8", errors="replace")
        if proc.returncode:
            raise ValueError(proc.stderr.strip() or proc.stdout.strip() or "ADB read failed")
        return proc.stdout.splitlines()
    return read


def layer_names(lines):
    """Some Android builds wrap --list entries in RequestedLayerState metadata."""
    for raw in lines:
        name = raw.strip()
        if name.startswith("RequestedLayerState{"):
            match = re.fullmatch(r"RequestedLayerState\{(.+?#\d+)(?:\s+.*)?\}", name)
            if not match:
                continue
            name = match[1]
        if name:
            yield name


def capture(read, layer, seconds, poll):
    if not 1 <= seconds <= 86400 or not 0.05 <= poll <= 1:
        raise ValueError("use 1–86400 seconds and a poll period of 0.05–1 second")
    if list(layer_names(read("--list"))).count(layer) != 1:
        raise ValueError("choose a single exact active layer name from the layers command")
    query = "--latency " + shlex.quote(layer)
    initial = sf_times(read(query))
    if not initial:
        raise ValueError("no valid presentation history for that layer")
    # Ignore previous activity and start at the first new presentation.
    records = [initial[-1]]
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        time.sleep(min(poll, max(0, deadline - time.monotonic())))
        join_snapshot(records, sf_times(read(query)))
    samples = records[1:]
    if len(samples) < 3 or (samples[-1] - samples[0]) / NS < seconds * 0.9:
        raise ValueError("active presents cover too little of the requested run. "
                         "Check the layer, interruptions or stalled output")
    return samples


def save_csv(path, samples):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["present_ns"])
        writer.writerows((t,) for t in samples)

def display(result):
    print(f"{result['duration_s']:.2f} s   {result['intervals']} intervals   "
          f"{result['average_fps']:.2f} FPS   target {result['target_fps']:g}")
    print(f"Median {result['median_ms']:.2f} ms   p95 {result['p95_ms']:.2f} ms   "
          f"p99 {result['p99_ms']:.2f} ms   worst {result['worst_ms']:.2f} ms "
          f"at {result['worst_at_s']:.3f} s")
    print(f"p99 equivalent {result['p99_equivalent_fps']:.2f} FPS   "
          f"slowest 1% {result['slowest_1pct_fps']:.2f} FPS")
    print(f"Over 1.5 periods {result['over_1_5_periods_pct']:.2f}%   "
          f">50 ms {result['over_50ms']}   >100 ms {result['over_100ms']}")
    if "average_watts" in result:
        print(f"Energy {result['millijoules_per_interval']:.2f} mJ per present interval")
    if result["gaps_ge_1s"]:
        print("Check for pauses or gaps >=1 s. All intervals were retained.")
    if result["intervals"] < 100:
        print("Too few intervals for a stable tail estimate.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    layers = commands.add_parser("layers", help="list active layers, optionally filtered")
    layers.add_argument("filter", nargs="?", default="")
    record = commands.add_parser("capture", help="record one active Android layer")
    record.add_argument("layer")
    record.add_argument("output", type=Path)
    record.add_argument("--seconds", type=float, default=60)
    record.add_argument("--poll", type=float, default=0.4)
    for sub in (layers, record):
        sub.add_argument("--adb", help="path to adb")
        sub.add_argument("--serial", help="select one device")
    report = commands.add_parser("report", help="summarize one or more timestamp traces")
    report.add_argument("traces", type=Path, nargs="+")
    report.add_argument("--watts", type=float, help="mean measured watts for a single trace")
    for sub in (record, report):
        sub.add_argument("--target", type=float, default=60)
        sub.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.action == "layers":
        for name in layer_names(adb_reader(args.adb, args.serial)("--list")):
            if args.filter.casefold() in name.casefold():
                print(name)
        return
    if args.action == "capture":
        if args.output.exists():
            raise ValueError(f"{args.output} already exists. Choose a new file")
        data = capture(adb_reader(args.adb, args.serial), args.layer, args.seconds, args.poll)
        results = [(args.output, summarize(data, args.target))]
        save_csv(args.output, data)
    else:
        if args.watts is not None and len(args.traces) != 1:
            raise ValueError("use --watts with a single trace")
        results = [(p, summarize(load_times(p), args.target, args.watts)) for p in args.traces]
    if args.json:
        print(json.dumps([{"trace": str(p), **r} for p, r in results], indent=2))
    else:
        for path, metrics in results:
            print(f"\n{path}")
            display(metrics)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.TimeoutExpired, csv.Error) as exc:
        sys.exit(f"framebench: {exc}")
