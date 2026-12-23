# Managing a run

Use one private directory per experiment, ABI, revision and device. Keep the skill installation clean. The helpers use Python 3.11+ and the standard library. The examples below use a POSIX shell in the skill directory. In PowerShell, assign paths with `$R = 'D:\Ports\Demo\runs\arm-001'` and use `py -3 -B`. Use `$LASTEXITCODE` immediately after each native tool. In a POSIX shell use `$?`. Stop on unexpected nonzero exits. Avoid piping a failing command into another process that masks its status.

## Rehearse without a game

```sh
python -B -m unittest discover -s scripts -v
python -B scripts/runbook.py demo
python -B scripts/runbook.py doctor
```

The demo creates temporary synthetic inputs, evaluates a two-second recording, records a failed timing review, changes the trace and detects the stale evidence. Expect 60.00 FPS, a 110.67 ms worst interval and 0.50× simulation speed. Exit 0 means the rehearsal found the intended problems. The temporary directory is discarded. The doctor only queries PATH. Check the project's local SDK, Gradle wrapper, JDK, NDK host directory, build tools and platform tools before concluding that a tool is unavailable. Verify versions against the project lock.

## Start with the requested scope

```sh
R="/project/runs/arm-001"
I="/project/inputs"
python -B scripts/runbook.py init "$R" --project demo --revision dev-42 --abi arm64-v8a --goal boot
python -B scripts/port.py snapshot "$I" "$R/proof/before.json"
```

Choose a previously unused R outside I and outside the skill. Verify the input identity and record your review, tool versions, source commit, settings, baseline and goal in `RUN/proof/context.txt`. Include whether the device uses a native bridge. Store the files themselves under `proof/`. Evidence paths supplied to `mark` are relative to RUN even when the command runs from the skill folder.

```sh
python -B scripts/runbook.py mark "$R" inputs pass proof/before.json proof/context.txt --note "Matched dev-42 build and data, pinned host and runtime"
python -B scripts/runbook.py status "$R" --json
```

Only record what was actually checked. A reviewer determines pass, fail or blocked. The tool hashes files, tracks ordering and checks for later changes. It cannot judge the truth of notes. A run defaults to inputs through performance. Use `--start package --goal gameplay` to evaluate an existing APK. Use `--start performance --goal performance` for a benchmark alone. Earlier stages are outside that review. Always compare original inputs for the scope, including a supplied APK. A missing comparison remains an explicit limitation.

For a saved rehearsal add `--fixture` to `init`. The run stays labeled FIXTURE ONLY. A completed exercise remains ineligible for a real sign-off. For a trace-only review place the supplied trace and notes in a dedicated input directory with RUN as its sibling. If the originals are mixed with unrelated files, record their individual hashes before and after the review and clearly label any snapshots of a staging copy.

## Record evidence at each stage

| Stage | Example files under proof/ | Reviewer test |
|---|---|---|
| inputs | before.json, context.txt | Verify identity and provenance, space, read-only mapping and matching versions |
| codegen | manifest.toml, command.json, output.log, result.json, dispatch.json | Verify actual tool success, stable source hashes, reviewed overrides and expected entries |
| native | build.log, imports.txt, symbols.txt, build-id.txt | Match ABI, definitions, imports, runtime and symbol ownership |
| package | apk.json, signature.txt, installed.txt | Check every required library, signer, packaged ABI and actual installed hash |
| boot | launch.txt, runtime.log, first-frame.png | Verify the guest progressed beyond launcher and loading screen |
| gameplay | route.txt, before.png, after.png, audio.txt | Demonstrate a state-changing action, normal movement, sound and recovery |
| performance | original.csv, window.json, clock.json, control.txt | Select a valid continuous window, verify pace and compare tails against the same scene |
| integrity | before.json, after.json, diff.json | Inspect added, removed and changed original files, explain any difference |

For codegen, use `RUN/proof/attempt-01` as the new manifest directory. The wrapper will create its own `evidence` folder there. A failed attempt can be captured directly.

```sh
python -B scripts/runbook.py mark "$R" codegen fail proof/attempt-01/evidence/output.log proof/attempt-01/evidence/result.json --note "Generator exited 7, investigate the first unresolved branch"
python -B scripts/runbook.py status "$R"
```

The example exit is illustrative. Substitute observed outcomes. Keep logs free of credentials. If the device is unavailable, save an environment report and record `blocked` at that step. Keep later observations in proof until prerequisites are resolved. To retry, save new evidence with a distinct name and mark the same stage again. Use a fresh run for a changed SDK, executable, ABI, device or performance experiment. Cross-reference the control's revision and artifact hash in context.txt.

## Close or resume

```sh
python -B scripts/port.py snapshot "$I" "$R/proof/after.json"
python -B scripts/port.py compare "$R/proof/before.json" "$R/proof/after.json" > "$R/proof/diff.json"
```

Use unused names for shell redirection. Inspect the exit code and JSON. If they show zero differences and the selected stages passed, finish with the commands below.

```sh
python -B scripts/runbook.py mark "$R" integrity pass proof/before.json proof/after.json proof/diff.json --note "No input changes found"
python -B scripts/runbook.py status "$R" --json
```

On failure still perform the comparison. Attach its files to the failed step or include them in the report. Never label changed inputs clean. Do not repair originals automatically. Preserve the differences and investigate.

- `init` refuses an existing directory. `mark` exit 0 means the event was recorded, including an explicit failure. It requires a note and at least one nonempty local evidence file. Each event records UTC, SHA-256 values and the hash of the previous event.
- `status` returns 0 for a complete recorded scope and 1 when unresolved. Parse JSON only if it exists. Invalid input or a broken history can instead produce a diagnostic on stderr and nonzero exit. The first unfinished step is `next`. Replacing an upstream review removes later passes from the active view. The old events remain in `history/`.
- If a file changed or is missing, status shows `stale` and treats dependent passes as unverified. Recover the exact file from a trusted copy or rerun that step and repeat dependent reviews. Keep one writer per run. Never edit history to force a pass. These hashes detect accidental changes. They provide no authentication against an editor who can replace the run.
- For a transfer, preserve bytes and relative paths. Recheck `status` after the move. Save the head digest outside the run if you need to detect lost trailing records. Recheck installed hashes, SDK and user constraints independently.

## Handoff format

```text
Goal / scope / revision / ABI / execution mode
Control build ID and APK SHA-256 / one change under test
Device, OS, driver, resolution, refresh, thermal and cache state
Highest verified milestone / first unproven milestone
Command, working directory, exit status, exact output path
Scene, input event and visible response / audio evidence
Fixed window, count, FPS, p95, p99, worst gap and clock ratio
Original input diff / known regressions / keep or revert
Next test, expected observation and alternative explanation
Private run path and history head
```

Use “unmeasured” when evidence is unavailable. A generated template, synthetic fixture or stale recording cannot prove a device result.
