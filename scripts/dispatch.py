"""Audit reviewed PowerPC function ranges against generated SetFunction calls."""
import argparse
from bisect import bisect_right
import json
from pathlib import Path
import re
import sys
import tomllib

CALL = re.compile(r"\s*\w+->SetFunction\(\s*(0[xX][\da-fA-F]{1,8})\s*,\s*"
                  r"&?([A-Za-z_]\w*)\s*\);\s*(?://.*)?")
ADDRESS = re.compile(r"(?:0[xX])?[0-9a-fA-F]{1,8}")


def address(key):
    if not ADDRESS.fullmatch(key) or int(key, 16) % 4:
        raise ValueError(f"{key} must be a four-byte aligned 32-bit hexadecimal guest VA")
    return int(key, 16)


def ranges(tables):
    entries = []
    for path in tables:
        data = tomllib.loads(path.read_text(encoding="utf-8-sig"))
        if set(data) != {"functions"} or not isinstance(data["functions"], dict):
            raise ValueError(f"{path.name} must be a functions-only table")
        for key, body in data["functions"].items():
            va = address(key)
            if not isinstance(body, dict) or set(body) != {"size"}:
                raise ValueError(f"{key} must use a size-only override")
            size = body["size"]
            if type(size) is not int or size <= 0 or size % 4 or va + size > 1 << 32:
                raise ValueError(f"invalid byte extent for {key}")
            entries.append((va, va + size))
    entries.sort()
    for (_, end), (start, _) in zip(entries, entries[1:]):
        if start < end:
            raise ValueError(f"overlapping or duplicate definition at 0x{start:08X}")
    return entries


def audit(paths, tables=(), targets=()):
    intervals = ranges(tables)
    starts = [a for a, _ in intervals]
    expected = set(starts) | {address(t) for t in targets}
    registered = {}
    repeats = 0
    for path in paths:
        count = 0
        with path.open(encoding="utf-8-sig") as src:
            for n, line in enumerate(src, 1):
                if line.lstrip().startswith("//") or "SetFunction" not in line:
                    continue
                match = CALL.fullmatch(line)
                if not match:
                    raise ValueError(f"unrecognized SetFunction at {path.name} line {n}")
                key, symbol = match.groups()
                va = address(key)
                if va in registered:
                    if registered[va] != symbol:
                        raise ValueError(f"conflicting registrations at {key}")
                    repeats += 1
                registered[va] = symbol
                count += 1
        if not count:
            raise ValueError(f"no recognized registrations in {path.name}")
    missing = []
    for va in sorted(expected - registered.keys()):
        i = bisect_right(starts, va) - 1
        item = {"guest_va": f"0x{va:08X}"}
        if i >= 0 and intervals[i][0] < va < intervals[i][1]:
            item["inside_reviewed_range"] = f"0x{starts[i]:08X}"
        missing.append(item)
    return dict(registered_addresses=len(registered), distinct_symbols=len(set(registered.values())),
                repeated_pairs=repeats, checked_targets=len(expected), missing=missing,
                coverage=("inventory only" if not expected else "supplied targets only"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registration", nargs="+", type=Path)
    parser.add_argument("--table", action="append", type=Path, default=[],
                        help="size-only functions TOML, repeat for each include")
    parser.add_argument("--target", action="append", default=[], help="observed guest VA in hex")
    args = parser.parse_args()
    try:
        report = audit(args.registration, args.table, args.target)
    except (OSError, ValueError) as err:
        parser.error(str(err))
    print(json.dumps(report, indent=2))
    return int(bool(report["missing"]))


if __name__ == "__main__":
    sys.exit(main())
