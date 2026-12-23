---
name: xbox360-android-port
description: Plan, build, debug and benchmark a native Android port from a supplied Xbox 360 development build and matching game data. Use for PowerPC static recompilation, ShiftGlue or ReXGlue manifests, branch and callback analysis, ARM64 or x86-64 ABI builds, Android launch, Vulkan rendering, audio, input and repeatable performance work.
---

# Xbox 360 builds on Android

Start with the exact revision the user supplied. Identify their goal for this run, such as a compatibility report, first boot or measured gameplay. Inspect existing project files, changes, logs and installed tools before regenerating anything. A project with a broken render path rarely needs to restart at disc extraction.

## Workflow

1. **Identify the inputs.** Read [Inputs and reproducibility](references/inputs.md). Work with the user's own source material or licensed development build. Keep each original read-only. Distinguish the disc filesystem, the executable that produced the translation, and the data tree opened at runtime. An ISO alone does not establish that an executable can be used. Require an authorized unprotected input for translation. Stop at protected inputs. Never supply keys or instructions to defeat protection.
2. **Prove the translation.** Read [Generating and auditing code](references/translation.md). Pin the host recompiler, matching runtime and headers. Try the smallest known-good sample, then generate the main image from a fresh manifest directory. Resolve actual branch and table diagnostics with evidence. Isolate secondary images.
3. **Prove the Android package.** Read [Android and runtime](references/android.md). Validate the generated symbols, native dependencies, package ABI, signature and installed hash. Start with one ABI. Keep executable registration, runtime startup and Android surface lifetime observable.
4. **Reach a playable scene.** Read [Graphics, audio, controls and imports](references/gameplay.md). Track distinct input, simulation, audio and presentation progress through menus and transitions. Test at least one action that changes game state.
5. **Measure and optimize.** Read [Performance experiments](references/performance.md). Collect a baseline from a named scene, then test one hypothesis at a time. Make the slow path visible. Preserve normal game time, sound, content and required synchronization. Treat 60 FPS as a target to verify.
6. **Deliver evidence.** Compare the input snapshots. Include exact command output, raw measurements, observable game time, unedited screenshots, failure logs, device and ABI, installable artifacts and unresolved issues. Distinguish translated and native ARM64 results. Keep artifacts local unless the user approves a specific destination and scope.

[Worked case and failure index](references/case.md) records how a football title went from a nine-target codegen error to Android Kick Off. Its function addresses, renderer settings, module list and results apply only to that revision.

## Included tools

All helpers run with Python 3.11+ and the standard library. Run each with --help. Use a separate working directory and an explicit device serial.

- [port.py](scripts/port.py) inventories inputs, compares hashes, writes a minimal reviewable TOML and runs a host compiler with captured output in an unused directory.
- [framebench.py](scripts/framebench.py) enumerates Android layers, records SurfaceFlinger presentations and analyzes traces. Use the timestamps of the game surface.
- [windowbench.py](scripts/windowbench.py) checks complete device uptime windows and compares elapsed game time with a control. Use [the worked measurement example](references/performance.md) and [boundary tests](scripts/test_windowbench.py).
- [test_port.py](scripts/test_port.py) exercises the helpers on synthetic files. It contains no game data.

Keep a run ledger with the input revision, tool hashes, build flags, one change, expected effect, measured result, failure evidence and decision. Reuse an existing successful build as a control. If a target is missed, preserve both runs, explain what changed and identify the next discriminating measurement. Do not promise universal compatibility or performance.
