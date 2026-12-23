---
name: xbox360-android-port
description: Recompile authorized Xbox 360 PowerPC builds for Android, resume an existing port, and diagnose or verify real gameplay. Use for ISO inventory, ShiftGlue or ReXGlue codegen, unreachable branches, virtual tables, missing callbacks, ARM64 or x86-64 native builds, APK checks, Android crashes, Vulkan stalls, audio, input, slow simulation and frame pacing.
---

# Xbox 360 builds on Android

Find the first claim that lacks evidence. Start there. A working menu can be the best control for a broken match. A build that links can still lack a callback. A high presentation rate can hide a slow simulation.

## Choose a starting point

1. Read the user's goal and existing project instructions. Inventory git changes, local artifacts, device availability and the last useful log. Identify the exact revision, ABI, SDK pair and known-good control. Preserve the existing work.
2. Keep the skill checkout separate from inputs and all private work. Resolve helper paths from this file's directory. Use Python 3.11+ with `-B`. Use absolute project paths, quote spaces and keep raw output local. On Windows `py -3 -B` works with a suitable Python launcher.
3. For a first visit or an offline machine, run `python -B scripts/runbook.py demo` from this directory. Its deliberate performance failure tests the reviewer. Run `python -B scripts/runbook.py doctor` for a PATH inventory. A missing PATH entry can still be present under an SDK root. Neither command builds a title.
4. For a handoff, run `python -B scripts/runbook.py status RUN --json`. Review the referenced artifacts and verify hardware identity before trusting a recorded pass. See [Managing a run](references/operations.md) for a new run, recovery, status codes and a report format. Answer a narrow diagnosis directly when no run is needed.

For an unknown host or kit, run the [two-function PowerPC probe](references/probe.md). This path exercises the real host generator and can build a standalone Android test APK. Keep it separate from a title build.

## Follow the evidence

Read the matching reference before changing the project. Advance only as far as the user requests and the evidence supports.

| Situation | What to do | Proof to retain |
|---|---|---|
| ISO, files or unknown revision | [Identify and protect inputs](references/inputs.md). Work with supplied material and an authorized unprotected executable. Stop translation at protected inputs. Never provide keys or bypass instructions. | Original snapshot, matching data and build identity, host and target versions |
| Generator failure or callback fault | [Translate and audit](references/translation.md). Review a minimal manifest, generate in a fresh directory, classify each edge and audit registration. | Exit code, exact log, range evidence, symbols, registry and input diff |
| Native or packaging failure | [Build one ABI](references/android.md). Match headers and runtime, check libraries, verify signer and installed package. | Build ID, dependencies, APK digest, device and execution ABI |
| Launch, black screen, muted audio, stuck menu | [Trace the runtime](references/gameplay.md). Separate guest progress, presentation, input, audio and surface lifecycle. | First failing event or a repeatable scene with visible action and audio evidence |
| Slow play, judder or high power draw | [Measure a controlled scene](references/performance.md). Compare a matched baseline with one change. Keep clock, content, audio and synchronization intact. | Raw trace, fixed window, tails, clock ratio, device load, before and after |
| Unexpected regression or mixed results | [Triage by symptom](references/triage.md). Test the cheapest observation that distinguishes two explanations. | Reproducer, rejected explanation, rollback point and next experiment |

The [worked FIFA 17 case](references/case.md) illustrates the path through these stages. Re-derive addresses, module behavior and limits for each new revision. For exact command sequences and helper contracts see [operations](references/operations.md).

## Finish every attempt

Recheck the original inputs even after a failure. Report the scope that was actually tested, command and exit status, exact relevant output, evidence paths, artifacts, open risks and next discriminating test. Label fixtures, emulators with a native bridge and physical phones separately. Preserve the working control during experiments. Keep code, data, logs and screenshots private unless a specific share is authorized. A tool exit, a boot, a playable scene and sustained performance each need their own proof.
