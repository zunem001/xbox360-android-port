"""Generate two original PPC tests for a compatible ReXGlue host. No game needed."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import sys

from port import differences, snapshot, write_json

# Separate translation units make an accidentally omitted case observable.
CASES = {
    "step": (
        "  #_ REGISTER_IN r4 31\n  addi r3, r4, 11\n  blr\n  #_ REGISTER_OUT r3 42",
        (0x3864000B, 0x4E800020),
    ),
    "word": (
        "  #_ REGISTER_IN r4 0x10000\n  #_ MEMORY_IN 00010000 01 23 45 67\n"
        "  lwz r3, 0(r4)\n  stw r3, 8(r4)\n  blr\n"
        "  #_ REGISTER_OUT r3 0x01234567\n  #_ MEMORY_OUT 00010008 01 23 45 67",
        (0x80640000, 0x90640008, 0x4E800020),
    ),
}


def prepare(root):
    root.mkdir(exist_ok=False, parents=True)
    src = root / "in"
    src.mkdir()
    (root / "out").mkdir()
    for name, (asm, words) in CASES.items():
        label = "test_" + name
        (src / f"{name}.bin").write_bytes(struct.pack(f">{len(words)}I", *words))
        (src / f"{name}.map").write_text(f"00000000 t {label}\n", encoding="ascii")
        (src / f"{name}.s").write_text(f"{label}:\n{asm}\n\n", encoding="ascii")
    write_json(root / "before.json", snapshot(src))


def verify(folder):
    for header in ("ppc_config.h", "ppc_test_decls.h"):
        if not (folder / header).stat().st_size:
            raise ValueError(f"empty {header}")
    declarations = (folder / "ppc_test_decls.h").read_text(encoding="utf-8")
    for name in CASES:
        if f"{name}_82010000" not in declarations:
            raise ValueError(f"probe_main.cpp expects {name}_82010000, check the installed SDK")
        functions = (folder / f"{name}.functions.cpp").read_text(encoding="utf-8")
        tests = (folder / f"{name}.cases.cpp").read_text(encoding="utf-8")
        if "DEFINE_REX_FUNC(" not in functions or f"test_{name}" not in tests or "TEST_CASE(" not in tests:
            raise ValueError(f"missing expected function or test case for {name}")


def generate(root, tool):
    tool = tool.resolve(strict=True)
    argv = [str(tool), "recompile-tests", "--bin-dir", "in", "--asm-dir", "in", "--output", "out"]
    with tool.open("rb") as stream:
        tool_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    before = snapshot(root / "in")
    write_json(root / "command.json", dict(argv=argv, cwd=str(root.resolve()), sha256=tool_hash))
    with (root / "output.log").open("xb") as log:
        proc = subprocess.run(argv, cwd=root, stdout=log, stderr=subprocess.STDOUT)
    changed = differences(before, snapshot(root / "in"))
    write_json(root / "result.json", dict(exit_code=proc.returncode, changed=changed))
    if proc.returncode or changed:
        raise ValueError(f"exit {proc.returncode}, changed inputs {len(changed)}, see {root / 'output.log'}")
    verify(root / "out")
    write_json(root / "generated.json", snapshot(root / "out"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("destination", type=Path, help="a fresh directory outside any inputs")
    cli.add_argument("--tool", type=Path, help="trusted host binary with recompile-tests support")
    args = cli.parse_args()
    prepare(args.destination)
    if args.tool:
        generate(args.destination, args.tool)
        print("Generated both test units. Compile and execute them separately to verify behavior.")
    else:
        print("Prepared two synthetic PPC programs. No compiler was invoked.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as err:
        sys.exit(f"probe: {err}")
