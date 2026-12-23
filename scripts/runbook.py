"""Resume a private porting run from hashed evidence. Standard library only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

from framebench import NS, save_csv
from port import differences, is_link, snapshot, write_json
from windowbench import fixed_window, pace

STEPS = {
    "inputs": "Match the revision, toolchain and source inventory (inputs.md)",
    "codegen": "Review the manifest, tool exit, input diff and dispatch audit (translation.md)",
    "native": "Verify symbols, imports, build IDs and target ABI (android.md)",
    "package": "Check the APK, signer, dependencies and install identity (android.md)",
    "boot": "Capture guest startup on the named device (android.md)",
    "gameplay": "Prove scene progress, input response, image and audio (gameplay.md)",
    "performance": "Compare fixed windows, game clock and frame tails (performance.md)",
    "integrity": "Recheck the original inputs and summarize any changes (inputs.md)",
}
ABIS = ("arm64-v8a", "x86_64")
STATES = ("pass", "fail", "blocked")


def initialize(root, project, revision, abi, start="inputs", goal="performance", fixture=False):
    stages = list(STEPS)
    selection = stages[stages.index(start):stages.index(goal)+1]
    if not selection or abi not in ABIS or not project.strip() or not revision.strip():
        raise ValueError("use a project, revision, ABI and ordered start and goal")
    if selection[-1] != "integrity":
        selection.append("integrity")
    root.mkdir(parents=True, exist_ok=False)
    (root / "proof").mkdir()
    (root / "history").mkdir()
    write_json(root / "run.json", dict(schema=1, project=project, revision=revision,
                                       abi=abi, stages=selection, fixture=fixture))


def safe_file(root, name):
    rel = Path(name)
    if rel.anchor or ".." in rel.parts or not rel.parts or rel.parts[0] != "proof":
        raise ValueError("name evidence relative to RUN, starting with proof/")
    p = root
    for part in rel.parts:
        p = p / part
        if is_link(p):
            raise ValueError("links are not evidence")
    if not p.is_file() or not p.stat().st_size:
        raise ValueError("expected a nonempty evidence file")
    return p


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect(root):
    root = root.resolve(strict=True)
    metadata = root / "run.json"
    config = json.loads(metadata.read_bytes())
    stages = config["stages"]
    if config["schema"] != 1 or not stages or stages[-1] != "integrity":
        raise ValueError("unsupported run format")
    history = root / "history"
    if is_link(history) or not history.is_dir() or is_link(metadata):
        raise ValueError("invalid run directory")
    records, previous = {}, digest(metadata)
    events = sorted(history.glob("*.json"))
    for number, path in enumerate(events, 1):
        if is_link(path) or path.name != f"{number:06d}.json":
            raise ValueError("history sequence is broken")
        item = json.loads(path.read_bytes())
        stage = item["stage"]
        if (item["previous"] != previous or stage not in stages or item["state"] not in STATES
                or not item["files"] or not item["note"].strip()):
            raise ValueError(f"invalid record or broken history at {path.name}")
        previous = digest(path)
        # Replacing a prerequisite makes every later assessment obsolete.
        for obsolete in stages[stages.index(stage)+1:]:
            records.pop(obsolete, None)
        records[stage] = item
    rows, next_stage = [], None
    for stage in stages:
        item = records.get(stage)
        state, issues = "pending", []
        if item:
            state = item["state"]
            for name, expected in item["files"].items():
                try:
                    if digest(safe_file(root, name)) != expected:
                        issues.append(f"changed {name}")
                except (ValueError, OSError):
                    issues.append(f"missing or invalid {name}")
            if issues:
                state = "stale"
            elif next_stage and state == "pass":
                state = "unverified"
        if next_stage is None and state != "pass":
            next_stage = stage
        rows.append(dict(stage=stage, state=state, issues=issues,
                         note=item["note"] if item else "", files=item["files"] if item else {}))
    return dict(**config, checks=rows, next=next_stage, action=STEPS.get(next_stage),
                events=len(events), head=previous,
                complete=next_stage is None and not config["fixture"])


def mark(root, stage, state, files, note):
    result = inspect(root)
    if stage not in result["stages"] or state not in STATES or not note.strip() or not files:
        raise ValueError("expected an in-scope stage, outcome, evidence and note")
    current = result["next"]
    if current and result["stages"].index(stage) > result["stages"].index(current):
        raise ValueError(f"resolve {current} first, retain later evidence in proof/")
    hashes = {Path(f).as_posix(): digest(safe_file(root, f)) for f in files}
    event = dict(stage=stage, state=state, files=hashes, note=note,
                 utc=datetime.now(timezone.utc).isoformat(), previous=result["head"])
    write_json(root / "history" / f"{result['events']+1:06d}.json", event)


def show(result):
    tag = "FIXTURE ONLY" if result["fixture"] else "REVIEWER RECORD"
    print(f"{tag} | {result['project']} | {result['revision']} | {result['abi']}")
    for row in result["checks"]:
        print(f"{row['stage']:12} {row['state']:11} {row['note']}")
        for issue in row["issues"]:
            print("  " + issue)
    if result["next"]:
        print("Next | " + result["action"])
    elif result["fixture"]:
        print("Rehearsal complete. No game or device was tested.")
    else:
        print("Recorded scope complete. Inspect the attached evidence before sign-off.")


def demo(root):
    """Make an intentional false positive for mean FPS, then detect evidence drift."""
    initialize(root, "Practice", "synthetic-1", "arm64-v8a", "performance", "performance", True)
    source = root / "sample"
    source.mkdir()
    (source / "readme.txt").write_text("Synthetic input only", encoding="utf-8")
    before = snapshot(source)
    trace = root / "proof/presents.csv"
    # Two seconds at 60 mean FPS with one long frame, then a short burst.
    times = [NS + i * NS // 60 for i in range(121)]
    times[30:36] = [times[36] - (36-i)*1_000_000 for i in range(30, 36)]
    save_csv(trace, times)
    metrics = fixed_window(trace, 1, 2)
    timing = pace(6, 2, 12, 2)
    worst = metrics["intervals"]["worst_ms"]
    if metrics["fixed_fps"] != 60 or worst < 100 or timing["relative_pace"] != 0.5:
        raise ValueError("fixture did not reproduce its expected timing fault")
    write_json(root / "proof/metrics.json", dict(window=metrics, clock=timing))
    mark(root, "performance", "fail", ["proof/presents.csv", "proof/metrics.json"],
         f"60.00 FPS mean | worst {worst:.2f} ms | simulation 0.50x")
    show(inspect(root))
    with trace.open("a", encoding="utf-8") as stream:
        stream.write("3100000000\n")
    if inspect(root)["checks"][0]["state"] != "stale" or differences(before, snapshot(source)):
        raise ValueError("fixture evidence or input check failed")
    print("Drift check | detected changed trace | synthetic source unchanged")
    print("Demo passed. No SDK, game, APK or device was used.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="rehearse a timing failure in a temporary directory")
    sub.add_parser("doctor", help="report command availability on PATH without launching tools")
    init = sub.add_parser("init", help="create a private empty run outside the input tree")
    init.add_argument("run", type=Path)
    for name in ("project", "revision"):
        init.add_argument("--" + name, required=True)
    init.add_argument("--abi", choices=ABIS, required=True)
    init.add_argument("--fixture", action="store_true",
                      help="keep a practice run clearly separate from device evidence")
    init.add_argument("--start", choices=list(STEPS)[:-1], default="inputs")
    init.add_argument("--goal", choices=list(STEPS)[:-1], default="performance")
    record = sub.add_parser("mark", help="record a reviewed result and hash its files")
    record.add_argument("run", type=Path)
    record.add_argument("stage", choices=STEPS)
    record.add_argument("state", choices=STATES)
    record.add_argument("files", nargs="+", help="paths within RUN, starting with proof/")
    record.add_argument("--note", required=True)
    report = sub.add_parser("status", help="verify history and report the next unproven step")
    report.add_argument("run", type=Path)
    report.add_argument("--json", action="store_true")
    args = cli.parse_args()
    if args.command == "demo":
        with tempfile.TemporaryDirectory() as temp:
            demo(Path(temp) / "demo")
        return 0
    if args.command == "doctor":
        print(json.dumps({tool: bool(shutil.which(tool)) for tool in
                          ("git", "rexglue", "shiftglue", "cmake", "ninja", "java", "adb",
                           "llvm-readelf", "llvm-nm", "apksigner", "zipalign")}, indent=2))
        return 0
    if args.command == "init":
        initialize(args.run, args.project, args.revision, args.abi, args.start, args.goal, args.fixture)
    elif args.command == "mark":
        mark(args.run, args.stage, args.state, args.files, args.note)
    result = inspect(args.run)
    if getattr(args, "json", False):
        print(json.dumps(result, indent=2))
    else:
        show(result)
    return int(args.command == "status" and not result["complete"])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as err:
        sys.exit(f"runbook: {err}")
