"""Read-only preflight for one ABI in a local Android APK. No SDK or extraction."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile
import zlib

MACHINES = {"arm64-v8a": 183, "x86_64": 62}
ELF = struct.Struct("<16sHHIQQQIHHHHHH")
PH = struct.Struct("<IIQQQQQQ")
LOCAL = struct.Struct("<4s5H3I2H")


def payload_offset(raw, info):
    raw.seek(info.header_offset)
    sig, *_, name, extra = LOCAL.unpack(raw.read(LOCAL.size))
    if sig != b"PK\x03\x04":
        raise ValueError("invalid local ZIP header")
    return info.header_offset + LOCAL.size + name + extra


def elf(stream, size, abi, page):
    """Read only the ELF header and bounded program header table."""
    ident, kind, machine, version, _, start, _, _, eh, stride, count, *_ = ELF.unpack(
        stream.read(ELF.size))
    if ident[:7] != b"\x7fELF\x02\x01\x01" or kind != 3 or version != 1 or eh != ELF.size:
        raise ValueError("expected a little-endian ELF64 shared object")
    if machine != MACHINES[abi]:
        raise ValueError(f"ELF machine {machine}, expected {MACHINES[abi]} for {abi}")
    if not (ELF.size <= start <= 2**20 and stride == PH.size and 0 < count <= 4096
            and start + count * stride <= size):
        raise ValueError("invalid or unsupported program header table")
    stream.read(start - ELF.size)
    aligns = []
    for _ in range(count):
        pt, _, off, va, _, filesz, memsz, align = PH.unpack(stream.read(stride))
        if pt != 1:
            continue
        if filesz > memsz or off + filesz > size:
            raise ValueError("PT_LOAD extends outside the library")
        if align < page or align & (align - 1) or (va - off) % align:
            raise ValueError(f"PT_LOAD alignment {align}, offset {off}, VA {va}, need {page}")
        aligns.append(align)
    if not aligns:
        raise ValueError("no PT_LOAD segments")
    return {"machine": machine, "load_segments": len(aligns), "min_align": min(aligns)}


def inspect_apk(path, abi, required=(), page=16384):
    errors, warnings, libraries = [], [], []
    seen, names, abis = set(), set(), set()
    # ZipFile moves its stream to the central directory. Hash on a fresh handle.
    with path.open("rb") as full_file:
        digest = hashlib.file_digest(full_file, "sha256").hexdigest()
    with path.open("rb") as raw, zipfile.ZipFile(raw) as apk:
        for item in apk.infolist():
            name = item.filename
            parts = name.split("/")
            if name in seen:
                errors.append(f"duplicate ZIP entry {name}")
                continue
            seen.add(name)
            if name.startswith("/") or "\\" in name or ".." in parts:
                errors.append(f"unsafe ZIP path {name}")
            if name.lower().endswith((".iso", ".xex", ".xex.dll", ".xiso", ".big")):
                errors.append(f"review unexpected disc or game material {name}")
            if not (len(parts) == 3 and parts[0] == "lib" and name.endswith(".so")):
                continue
            abis.add(parts[1])
            if parts[1] != abi:
                continue
            names.add(parts[2])
            row = {"path": name, "bytes": item.file_size}
            libraries.append(row)
            try:
                if item.compress_type == zipfile.ZIP_STORED:
                    row["zip_offset"] = payload_offset(raw, item)
                    if row["zip_offset"] % page:
                        errors.append(f"{name}: ZIP payload offset {row['zip_offset']} needs {page}")
                else:
                    warnings.append(f"{name}: compressed, confirm extraction at install")
                with apk.open(item) as stream:
                    row.update(elf(stream, item.file_size, abi, page))
            except (ValueError, RuntimeError, struct.error, zipfile.BadZipFile, zlib.error, EOFError) as err:
                errors.append(f"{name}: {err}")
        if "AndroidManifest.xml" not in seen:
            errors.append("missing AndroidManifest.xml")
    if not libraries:
        errors.append(f"no native libraries for {abi}")
    for missing in sorted(set(required) - names):
        errors.append(f"missing lib/{abi}/{missing}")
    return dict(sha256=digest, abi=abi, packaged_abis=sorted(abis), page_bytes=page,
                libraries=libraries, warnings=warnings, errors=errors, ok=not errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--abi", choices=MACHINES, required=True)
    parser.add_argument("--require", action="append", default=[], metavar="LIBNAME",
                        help="required library basename, repeat for each dependency")
    parser.add_argument("--page-kib", type=int, choices=[4, 16], default=16)
    args = parser.parse_args()
    try:
        report = inspect_apk(args.apk, args.abi, args.require, args.page_kib * 1024)
    except (OSError, ValueError, zipfile.BadZipFile, EOFError) as err:
        parser.error(str(err))
    print(json.dumps(report, indent=2))
    return int(not report["ok"])


if __name__ == "__main__":
    sys.exit(main())
