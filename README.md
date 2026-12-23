# Xbox 360 Android Port

[![Offline checks](https://github.com/zunem001/xbox360-android-port/actions/workflows/checks.yml/badge.svg)](https://github.com/zunem001/xbox360-android-port/actions/workflows/checks.yml)

An agent skill for bringing an authorized Xbox 360 build to Android and proving what works. Start with a new project, a failing recompiler log, an existing APK or a gameplay trace. The skill keeps a record of what passed and tells the next agent where to resume.

**[Agent entry point](SKILL.md) · [Run a first review](references/operations.md) · [Diagnose a failure](references/triage.md) · [Worked FIFA 17 case](references/case.md)**

## Try it in a minute

Use Python 3.11 or newer. The helpers use the standard library. The rehearsal runs offline without a game, SDK or device.

```sh
git clone https://github.com/zunem001/xbox360-android-port.git
cd xbox360-android-port
python -B scripts/runbook.py demo
python -B -m unittest discover -s scripts -v
```

On Windows use `py -3 -B` if `python` is unavailable. The demo gives an intentionally misleading benchmark.

```text
performance  fail        60.00 FPS mean | worst 110.67 ms | simulation 0.50x
```

The run averaged 60 presentations per second, stalled for over a tenth of a second and advanced the game clock at half speed. The rehearsal succeeds when it detects the problem and catches a subsequent change to the evidence.

## Run real PowerPC instructions

The [Android probe walkthrough](references/probe.md) takes two original PowerPC programs through a compatible host recompiler, CMake, APK packaging, signature verification and an Android launch. It checks register arithmetic, byte order and neighboring memory. The example ran twice through the Android 16 emulator's ARM64 translation layer. Real toolchain checks require a local SDK. No game files are needed.

## Give it to an agent

**Codex** — Clone into an unused skill directory, or put the checkout from above there. Start a new session. For an existing installation, review local changes before updating.

```sh
git clone https://github.com/zunem001/xbox360-android-port.git "$HOME/.codex/skills/xbox360-android-port"
```

**Other agents** — Point the agent at the absolute path to [SKILL.md](SKILL.md). Give it a separate project directory and permission to run the relevant local tools. An agent without shell access can review supplied artifacts and describe checks that still need to run.

> Use $xbox360-android-port to inspect my project. Preserve the originals, find the last verified milestone and continue from there. Start with one ABI. Keep an evidence record and show the exact failure if a step is blocked. Before calling gameplay smooth, verify visible input response, sound, game speed and frame pacing against a matched control.

## Pick the shortest route

| What you have | Guide | Useful tool |
|---|---|---|
| A disc, files or uncertain revision | [Inputs and reproducibility](references/inputs.md) | [Inventory and compare](scripts/port.py) |
| An authorized unprotected executable | [Manifest, generation and branches](references/translation.md) | [Review and run codegen](scripts/port.py) |
| Unregistered callbacks or conflicting ranges | [Dispatch audit](references/translation.md#check-dispatch-before-packaging) | [Check actual SetFunction entries](scripts/dispatch.py) |
| A build, APK or crash | [Native build and Android startup](references/android.md) | [Check ELF, ABI and ZIP layout](scripts/apkcheck.py) |
| A black screen, absent sound or stuck controls | [Gameplay and import](references/gameplay.md) | [Symptom guide](references/triage.md) |
| Poor pacing or slow gameplay | [Controlled experiments](references/performance.md) | [Capture](scripts/framebench.py) · [Fixed window and clock](scripts/windowbench.py) |
| Another developer's work | [Run management](references/operations.md) | [Resume and verify evidence](scripts/runbook.py) |

## What success means

A helper can check byte ranges and hashes. A reviewer still needs to confirm which build ran, whether input changed the scene, how audio behaved and whether the simulation kept up. See the [worked case](references/case.md) for a real progression through missing targets, secondary modules, rendering faults and a playable scene with remaining performance limits.

The repository contains guidance, Python tools and synthetic tests. Supply your own authorized source material, compatible host recompiler, matching runtime and headers, Android SDK and NDK, build project and test device for real builds. An ISO alone may be insufficient. The workflow preserves protected inputs and provides no decryption. Keep original files, generated code, APKs, device logs and credentials in a separate private workspace. Compatibility and frame rates depend on the title, revision and hardware.
