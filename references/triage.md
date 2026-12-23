# Triage from the first bad observation

Keep the original output. Identify the first event that differs from a passing control with the same revision and route. Work backward from a symptom only until two plausible causes predict different observations. Record the test and prediction before changing a setting.

## Choose a test

| Symptom | First comparison | Act on the result |
|---|---|---|
| Host tool exits before analysis | Compare `--help`, manifest dialect, version, current directory, configured files and a tiny authorized sample | Fix a broken environment first. Keep an unsupported or protected input out of the translation path. |
| Recurring unresolved address | Group edges by guest VA. Compare loaded section, branch type and enclosing function extent. | A branch back into a live block may need one corrected extent. A confirmed call entry needs its own mapping. Preserve the source PC. |
| First boot works, transition faults | Capture guest PC, LR, CTR, object, slot and current module. Run dispatch.py for that VA. | A missing valid start suggests a dispatch gap. A pointer to text or a count suggests a bad writer. Trace ownership before changing tables. |
| Link works on one ABI | Compare the first failing object using `llvm-readelf -h -d`, definitions using `llvm-nm` and exact link order | Rebuild mismatched archives. Preserve the symbol's calling convention, runtime feature flags and linkage. |
| APK installs, native load fails | Check installed path, base and split hashes, `primaryCpuAbi`, ELF machine, `DT_NEEDED` and signer | Identify the first missing dependency or mismatched split. Rebuild and sign. Never edit a signed package in place. |
| Launcher shows then disappears | Match the PID and build ID to the crash buffer. Separate Java exception, dynamic loader, JNI, renderer and guest thread. | Symbolize the first app PC with the matching build. Repeat cold and warm starts and the faulting transition. |
| Waiting after a module request | Compare loader result with the next lookup, event owner, signal and waiter | Distinguish a successful fallback from a missing required path. Preserve real status and signal ordering. |
| Blank screen with moving clock | Compare changing game-layer presents, acquired images, render submissions and the first rejected pipeline | Inspect surface recreation and attachments. A moving launcher or overlay is insufficient. Verify a frame before and after the change. |
| Crowds, effects or HUD disappear | Compare draw counts, descriptor contents, instance data, vertex fetch, resolve history and shader inputs | Restore one missing draw with a validated path. Check depth, blending, clipping and occlusion across cameras. |
| Audio starts then breaks up | Compare produced, queued and consumed samples, format and underruns around a transition | Separate decode starvation from output starvation. Measure audio drift and lifecycle recovery under load. |
| High displayed FPS, slow world | Use matched live clocks, guest updates, worker queue completions, audio rate and bridge mode | Distinguish duplicated frames, slow simulation and an accelerated in-game timer. Leave timebase and tick rate unchanged. |
| Rare stalls at steady mean | Locate the exact gap in device time. Correlate queue waits, compilation, resolve readbacks, storage and thermal changes. | Compare one warm run with one cold run. Check tail latency and the original scene before keeping a change. |
| Works on emulator only | Compare ABI execution path, GPU, Vulkan features, page size, memory pressure and lifecycle | Reproduce on a named physical device. Retain the emulator as a separate control. |

## Three short drills

### A missing target after a clean link

Capture one failing call and save the exact log. Check `dispatch.py` on that module and revision. If it reports an interior address, verify an alternate entry, thunk or incorrect extent using an authoritative map and reachable blocks. If a valid target exists in generated output, compare the linked object and runtime registration order. Reproduce the same route twice. A table containing a target is weak evidence when the loader never registered the table.

### A presentation spike after a resolve change

Compare input, scene, resolution, refresh, thermal state and cache state. If guest update progress is normal but a GPU wait spikes, log submission ID, wait reason, dependent reader, bytes and format. Place timestamps before and after the resolve on the same queue. Validate any candidate against an unoptimized path using odd dimensions, clipped rectangles, MSAA edges, byte orders and overlapping reads. Revert on visual divergence or incorrect synchronization. Collect screenshots outside the timed interval.

### A faster build with worse gameplay

Write a row per run for ABI, hardware or translation, build ID, content, average FPS, worst gap, clock ratio, audio underruns and action response. A change that improves the mean while slowing simulation, breaking controls, losing visible content or introducing gaps fails the gameplay review. Restore the last known-good build from a preserved artifact. Keep the failed run as evidence. Narrow the next experiment to one subsystem.

## Stop and preserve

If the input comparison changes, output ownership is unclear, the device identity differs, or the only build is protected, pause the affected step. Retain the evidence. Continue independent checks such as fixture tests, packaging inspection or trace analysis when feasible. Do not paper over missing behavior with universal success returns, fabricated timestamps or disabled features.
