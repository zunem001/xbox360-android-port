# Inputs and reproducibility

## First pass

Record the current project root, user-requested output, writable scratch volume, free space and existing git changes. Classify the platform from evidence. A PC, Xbox One, original Xbox or PlayStation release needs a different CPU and runtime workflow. A filename extension is weak evidence. Check disc metadata, architecture and build identity. A recognizable Xbox 360 title can have several media IDs, executables, languages and title updates.

Use a separate private project for each revision. One workable layout is inputs/disc, inputs/data, inputs/build, work/run-001, native, android, tests and evidence. Keep originals, proprietary generated source, dumps, caches and compiled game libraries out of version control. The skill repository should contain no per-title inputs. Snapshot the input tree before making changes and after testing. Keep saves, user content and shader caches under a separate writable root.

```sh
python scripts/port.py snapshot inputs before.json
python scripts/port.py snapshot inputs after.json
python scripts/port.py compare before.json after.json
```

These commands run from the skill folder. Substitute absolute project paths. The snapshot records relative paths, lengths, nanosecond modification times and SHA-256. It streams file contents. A full multi-gigabyte scan can perturb performance so finish it before starting a timed run. Prevent writes as well as detecting them. Mount input data read-only in the guest filesystem and direct configuration, caches and saves elsewhere.

## Disc versus build input

For an authorized, readable XDVDFS data volume, use an existing verified reader in listing mode before extracting into an empty directory. Confirm the expected partition by its volume descriptor and the directory tree. For a custom reader, each sector is 2048 bytes. Locate the descriptor at sector 32 relative to a supported partition start. Check both media signatures, little-endian root sector and directory length. Validate every directory link and byte extent against file size with 64-bit arithmetic. Limit nesting, entry count and name length. Reject path separators, dot components, case collisions, cycles, impossible overlaps and out-of-volume references. Never accept arbitrary archive names as destinations. Check extracted hashes against the same source extents.

Distinguish a readable filesystem from the payload inside an executable. A filesystem extractor cannot establish whether an XEX is suitable for translation. Record the supplied development build's identity, title ID, media ID, image base, entry point, module list and source provenance. Determine which content the runtime actually opens, including localized data, sidecar indexes, intro clips, DLC and optional updates. Do not mix an update's functions with the base image's table. If the required unprotected executable is unavailable, work on the Android shell and an independent fixture. State that limitation without attempting protection removal.

## Toolchain lock

Record the OS, compiler and CMake versions, host recompiler revision, target kit metadata, SDK include and library paths, Android platform, NDK, JDK, GPU overlay commit, shader compiler and validation versions. Save immutable checksums plus the exact command and working directory. Rebuild stale objects whenever the guest ABI, context layout, page-size assumptions, compiler flags, imports, SDK or runtime changes.

In the worked case, the matched host and ARM64 kits referenced ShiftGlue 0c2187cbdc1857029550f510f4d3d5bee36a57a6. The Windows host identified itself as 0.10.0.702-dev.g0c2187cb. The manifest used 0.10.0. The kit source was the Pinyon Shift v0.9.5 release at https://github.com/arcanite24/pinyon-shift/releases/tag/v0.9.5. Treat this as a reproducibility pin. For another project, verify that the host tool and target kit match each other, and inspect the local tool help and examples for changed flags before selecting a version.

## Evidence ledger

Save a minimal synthetic PowerPC sample, its expected behavior, observed tool output and a host test before spending time on a full image. Use synthetic code to separate a broken toolchain from game-specific control flow. Label a fixture pass separately from a game boot. Build a fresh run directory for each experiment and compare against an immutable control. Avoid logging machine credentials, signed URLs or game data contents.
