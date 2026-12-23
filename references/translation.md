# Translation and function discovery

## Generate a baseline

Use the pinned host executable on an authorized unprotected XEX. Review the text and file paths before running it. Run from the manifest directory so relative paths match. For example, from the skill root with absolute paths to the project:

```sh
python scripts/port.py manifest demo /project/inputs/build/default.xex /project/work/run-001 --sdk 0.10.0
python scripts/port.py review /project/work/run-001/demo_manifest.toml
python scripts/port.py codegen /sdk/bin/rexglue /project/work/run-001/demo_manifest.toml --authorized-unprotected
```

The example host accepts `rexglue codegen demo_manifest.toml`. Verify with the installed version. The script runs only the named local tool, preserves its combined output, exit code and input digests, and refuses existing output. Review every TOML include and use only trusted SDK tools. A manifest is a build configuration, never evidence of executable provenance. For a new attempt use run-002 and a new generated directory. Compare outputs instead of editing generated translation units by hand.

For a matching SDK the minimum shape is

```toml
[project]
name = "demo"
sdk_version = "0.10.0"
game_root = "../../inputs/build"

[entrypoint]
file_path = "../../inputs/build/default.xex"
out_directory_path = "generated/default"
includes = []
```

When justified, place definitions in a reviewed file beside the manifest and add its relative path to includes. A function key is a guest virtual start and size is its verified byte extent. Verify the SDK's syntax with a tiny synthetic example. Never transfer an address or size from a different image.

The wrapper supports the single-image layout above and functions-only TOML includes with size fields. It checks paths and sizes before launching anything. Keep the input tree separate from the entire attempt directory. Use a new folder per attempt. Review every resolved include. A valid configuration proves neither executable compatibility nor tool trust. Review the SDK's own examples separately for richer manifest dialects.

After invocation inspect `evidence/command.json` for argv, current directory and tool, manifest and include hashes. `output.log` preserves combined output bytes. `result.json` records the process exit and changed paths. Compare `before.json` and `after.json`. A missing snapshot, an unknown exit or a nonempty diff blocks acceptance. Snapshot the other inputs separately because codegen only inventories the configured game root. The helper is an observer. Run trusted tools against physically read-only inputs.

## Check dispatch before packaging

The following tiny fixture explains the audit format. Save the two blocks as `/project/work/ranges.toml` and `/project/work/register.cpp` in a scratch directory. The numbers are invented.

```toml
[functions."1000"]
size = 16
```

```cpp
registrar->SetFunction(0x1000, sub_1000);
registrar->SetFunction(0x1010, sub_1000);
```

```sh
python -B scripts/dispatch.py /project/work/register.cpp --table /project/work/ranges.toml --target 1010
python -B scripts/dispatch.py /project/work/register.cpp --table /project/work/ranges.toml --target 1004
```

The first call reports two registered addresses, one symbol and no missing targets. The second exits 1 and identifies `0x00001004` inside the reviewed range. Check whether a caller actually requires an independent entry before changing a range. For a real audit pass all registration shards for **one module** and repeat `--table` for every reviewed include. Supply observed guest addresses with repeated `--target` flags. The parser accepts literal one-line `registrar->SetFunction(0xADDRESS, symbol);` calls. Inspect unfamiliar syntax manually. It does not evaluate macros, block comments, conditionals, namespaces or runtime registration paths. An inventory with zero checked targets proves no coverage. Cross-check dispatch at runtime.

## Unresolved branch targets

1. Save each diagnostic with source PC, target, type and referring unit. Compare the number of unique targets with the number of incoming edges. Classify a direct entry, tail jump, internal label, switch entry, import thunk or data error.
2. Build an interval map from the authorized executable's loaded section headers. Map VA to the correct section offset, accounting for virtual padding. A disk offset, image-relative address, ARM program counter and guest VA are different coordinate spaces. Check executable range and four-byte alignment. On PowerPC read instruction words big-endian.
3. Starting from a known caller, disassemble with a tool configured for the correct PowerPC mode. Track reachable basic blocks. Include branch fallthrough when applicable, distinguish linked calls from tail calls, identify return paths and check the link and count registers at indirect transfers. Consult unwind and import records first. Avoid treating padding, embedded literals and jump tables as instructions.
4. If the target lies inside another verified function, check whether a secondary label or split is appropriate for this generator. If a standalone function is proven, record the exact extent, why it is an entry and how it returns. Reject conflicting extents. Regenerate and verify the resulting function table, then exercise the caller at runtime.
5. Log false positives as well as additions. A suggestion that merely makes codegen finish can hide a later dispatch error.

## Cases missed by direct control flow

Scan initialized read-only and writable data for aligned runs of pointers into executable sections. Require independent structural support such as a constructor writing the table pointer, a known virtual call slot, consistent unwind boundaries, aligned bodies or a runtime callback trace. Exclude switch tables and ordinary data arrays. Account for signed adjustments, thunks and interior entry points. Verify that every accepted pointer resolves to its intended dispatch mapping and that function declarations, definitions, imports and registration entries agree.

For an unregistered runtime target, capture guest PC, LR, CTR, SP, thread name, caller and object or table pointer before dispatch. Look at the last writer. Printable ASCII or a small integer in a code slot is a strong reason to examine data ownership and structure layout. Do not turn arbitrary data into executable entries. Reproduce the exact same input sequence after repair.

## Modules

Inventory imports by library and ordinal, exports, initialization order, relocation range, TLS and any secondary executable requested dynamically. Trace the load request, return status, subsequent lookup and consumer. A missing optional path followed by successful fallback is different from a required missing implementation. Support required secondary modules explicitly with separate manifests and dispatch namespaces or documented runtime facilities. Preserve error returns for absent optional devices. Never replace unknown functions with universal success. Retain the original diagnostic even when later gameplay succeeds.

## Scale and repeatability

Split very large translation units using deterministic lists. Build a distinct-symbol inventory with the target llvm-nm before stripping. Inspect table entries separately because several addresses may share a body. Batch registration if the compiler cannot handle one giant initializer. Verify all branches and callbacks after every repartition. Keep generated changes in overlay scripts that check their exact expected inputs and fail cleanly on another SDK revision.
