# Performance experiments for Android

## Scene protocol

Save a named menu route and input sequence with timestamps, team or character selection, camera, environment, controller type and a screenshot at each boundary. Hold resolution and presentation mode constant, preserve the normal game clock and leave sound and crowd rendering enabled. Separate the first boot, warm-up, open play, replays, restarts and pauses. A cutscene can have a separate cadence. Retain all intervals and label them. Do not select only the fastest seconds.

Record CPU architecture, native bridge, driver, runtime versions, display refresh, power mode, emulator host load, thermal state, shader cache state and any other active work. AVD host scheduling, GPU translation and physical phone throttling behave differently. Match the baseline and make at least two runs per change when practical. Keep recordings, large integrity scans, SDK builds and other heavy tools out of timed windows. Measure cold and warm runs separately.

```sh
python scripts/framebench.py layers --serial "$SERIAL" "$PACKAGE"
python scripts/framebench.py capture --serial "$SERIAL" "$LAYER" gameplay.csv --seconds 65
python scripts/framebench.py report gameplay.csv --target 60 --json
```

Pick the changing SurfaceView associated with the game process. Recapture the layer name after a restart. Confirm actual frames arrive. Do not substitute the launcher, UI thread or a static parent layer. If SurfaceFlinger latency access is unavailable or drops samples, use a supported Perfetto frame timeline or presentation timestamp source and record the limitation. Look for large gaps, rollovers and layer recreation. Preserve the raw trace and timestamps of actions. Make a separate screen recording to check motion and sound.

For a fixed 60-second window [a,b), count monotonic presentation timestamps in that interval, then divide by 60. Require a trace spanning both edges without known drops. The helper also reports an interval-based mean of (N-1)/(last-first). These definitions can differ slightly. Record p50, p95, p99, worst frame, count above 50 ms, spikes and number of full seconds at 60. Use 16.67 ms per frame as the 60 Hz budget. A mean near 60 can hide poor pacing or duplicated content.

Measure simulation independently. Read the match timer in two unedited screenshots and divide the difference by elapsed real time between them. Account for accelerated match clocks and play stoppages. Compare against a healthy run with the same match duration. Verify motion and input response, guest update counts, guest tick frequency, audio queue level, underruns before and after each window, and CPU/GPU timings. A higher presentation count accompanied by slower game time is a failed speed optimization.

## Measure a fixed window and the game clock

Run these examples from the skill root. Record elapsed device uptime on the same clock as presentation timestamps. Pick a full second inside the continuous capture and retain at least one sample beyond the end. If the start is 897 seconds and duration is 60, the helper includes a presentation at 897.000 and excludes one at 957.000.

```sh
python scripts/windowbench.py window gameplay.csv 897 --seconds 60 --target 60
python scripts/windowbench.py pace 164 68.94 510 68.32
```

Use the untrimmed capture. A CSV must contain an increasing present_ns column. A segment column lets the helper reject broken recordings across the window. Pre-check capture logs for timestamp loss when there are no segment labels. Inspect zero bins instead of silently removing them. The fixed FPS counts every presentation in the interval. Frame-gap percentiles use only pairs inside it. Inspect the preceding and following frames separately for a hitch at a boundary.

For pace, pass the observed in-game delta, observed wall time, reference in-game delta and reference wall time, all as elapsed seconds. The example returns roughly 0.319. Avoid pauses, timer resets, countdown sign mistakes, different half lengths, replays and scripted time jumps. The helper cannot identify duplicated frames, judge motion or establish cause. Preserve source screenshots with timestamps.

## Locate the stall

The layer helper accepts plain names and strips the `RequestedLayerState{...}` wrapper seen on Android 16. Use the actual changing game layer, often the `SurfaceView` entry with `(BLAST)#` and an ID. A `Background for` layer can mention the same package. Recheck the layer after Activity recreation. Never concatenate snapshots that have lost overlap. Preserve each recording as its own segment.

Read `intervals.worst_at_s` relative to the **first retained presentation**. `worst_start_ns` and `worst_end_ns` use the source clock and identify the same gap. For a fixed window, `largest_gap_in_window.ms` also includes gaps that straddle the edges. Its duration is clipped to the selected interval while its two timestamps retain the full original pair. Check `crosses_edge` before assigning a hitch to the scene. When a window contains zero presents the interval distribution is unavailable. The gap still counts.

For example, 3,600 presentations in 60 seconds can coexist with a 158 ms stall followed by a burst of 1 ms gaps. Inspect adjacent rows, check the trace source, align the clock domain with the worker and GPU events and compare real motion. A present timestamp cannot tell whether the frame changed. Even a perfect histogram needs a matched simulation reference.

## Find the limiting stage

| Observation | Measurement | Bounded experiment |
|---|---|---|
| One busy main thread | Sample PCs with matching build IDs and map to generated functions | Optimize frequent callees and check CPU time per update |
| Many worker wakeups | Count actual waits, signals, idle hint loops and runnable time separately | Sample stack walks, preserve signaling and test SDK placement hints |
| Swap thread spinning | Log issued, requested and completed fence values at the call site | Back off after unchanged polls only, reset immediately on progress |
| Expensive render thread | Count draws, updates, upload bytes, submissions and CPU time per frame | Reuse immutable bindings or batch descriptor writes with lifetime tests |
| High resolve traffic | Record format, size, MSAA, GPU timestamps and dependent reads | Coalesce aligned stores after comparing output against a scalar reference |
| Good CPU times but stutter | Inspect frame queue depth, missed vsync, thermal load and page faults | Compare pacing and cache states with the same scene |

Use thread ID and role together. A shared worker entry address can represent a pool of threads. Avoid forcing every worker onto the same core. Prefer the SDK's supported latency-critical placement for actual simulation, render and audio roles if available. Measure priority and affinity on the device. Busy waiting and forced thread yield can both be costly. Never remove synchronization, change guest tick frequency, fabricate fence completion or count artificial copies as extra game frames.

## Regression gates

Test startup twice after a crash fix. Exercise pause/resume, a replay and the previous faulting sequence. Compare a CPU reference for tile offsets, packed stores, byte order, channel exchange and edge handling. Check a fresh process for skipped resolves, device loss, unregistered targets, unbounded allocations, stuck audio or growing underrun counts. Report persistent warnings with their original log excerpts. If the result regresses, keep the known-good package and describe the tradeoff. Give the user a tested recommendation tied to the correct ABI and device.
