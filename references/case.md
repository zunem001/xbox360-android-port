# Worked case and failure index

These examples describe a privately supplied FIFA 17 Xbox 360 build. Re-derive names, code addresses and data inventories for any other image. All addresses below are diagnostic examples. There are no game files in the skill.

## What progressed

The EA-2548 input included an 8,738,846,720-byte disc image and an independently supplied, matching unprotected build executable. The ordinary executable in the ISO had a different hash. The launcher used 51 data files and that separate module. A successful disc import validated the data. A codegen success required the separate build input. This distinction prevented the importer from replacing the executable with a different version.

Using an isolated Windows host kit, the first useful codegen attempt reported nine unresolved targets. The project reviewed their reachable ranges and kept them in a manifest include. It then audited startup, method pointers and callback tables separately. The resulting build had 116 generated C++ units and 109,360 distinct guest symbols. The registration inventory was larger because many guest addresses shared bodies. Native verification checked the complete inventory and registration tables before boot.

Rechecking the generated registration file with [dispatch.py](../scripts/dispatch.py) found 630,731 unique guest addresses pointing to 109,694 symbols. Those symbols included 334 imports alongside the 109,360 guest symbols. All 307 explicitly reviewed starts were present across four include files. This is coverage of that list only. A dynamically constructed target can still be absent.

The example used an Android 16 API 36 AVD, NDK 29.0.14206865, minimum Android API 33 and CMake with Ninja. A matched prebuilt ARM64 runtime was paired with a separate x86-64 build from matching source. The x86-64-v3 binary depended on a compatible CPU. Do not select this tuning blindly. A private game library, thin native boot host, runtime, Vulkan plugin and C++ shared library went into each APK. Data remained outside the APK.

## Failures and tests

| Symptom | Evidence to gather | How this project responded |
|---|---|---|
| Unregistered target during startup | Caller, code range and dispatch mapping | Reviewed the callback at 0x83ACC720 and rebuilt the registration inventory |
| Another target at 0x82466DC0 | Pointers and neighboring method extents | Broadened the method-table audit and checked rejected candidates |
| Apparent target 0x46524F4D | Last writer, table slot and byte order | Its bytes spell FROM. Treat as suspected data until a real code reference is proven |
| Camera imports fail to link | Ordinals, argument lengths and expected absent status | Modeled a disconnected camera, then checked startup |
| Missing powdllzf.xex.dll or update path | Return status and subsequent progress | Recorded the lookup and followed the caller. Reaching gameplay demonstrated that these particular lookups did not stop that route |
| Missing stadium detail | Unsupported resolve format, draw and shader outcomes | Added and tested packed RGBA4 conversion, including byte order and partial words |
| Translated ARM64 SIGSEGV on vertex and packet stores | Guest store address and page watches | Announced only audited write ranges under the runtime lock. Kept the original stores and callback behavior |
| Crash in the swap path near a page boundary | ARM register holding the buffer, destination range and SDK writes | The SDK wrote 64 dwords including padding. A start 48 bytes before a page boundary still touched the next page. Announce the full 256-byte span on affected translators |
| Long-lived workers on a hot core | Actual waits, guest polling, high-frequency logging and timing | Sample diagnostic backchains, preserve underlying waits, test SDK placement hints and compare separately with a native run |

## Regression route

Record APK hash and reset only the process for this test. Use the same team selection, kits, practice drill, broadcast and pass. Capture the start and end match clock, stick movement, goal or stoppage, HUD, crowd, live audio, per-thread CPU and SurfaceFlinger times. Compare at least a minute of open play against an earlier version. Keep separately labeled replay samples. Report the exact device and bridge.

One prior set of three one-minute windows measured 55.18 FPS on x86-64. The translated ARM64 set averaged 32.37 FPS and its game clock advanced only about 15% as fast as the native x86-64 clock over comparable observed intervals. Fewer packed shader workgroups did not remove the 20 render-pass endings associated with 23 normal-play resolves per frame. A later four-pixel dispatch experiment still missed the target. These measurements illustrate why a new agent must check timing and correctness independently for every build.

## Swap fault and simulation retest

An ARM64 build under Android translation failed in the swap callback. The destination register ended 48 bytes before a 4 KiB boundary. The fault address was on the following page. Review of the exact SDK version established that the routine wrote 64 four-byte values, including padding. Reporting only the address of the first store would miss the rest of the command packet. The wrapper announced the complete, verified 256-byte write range through the SDK memory watch mechanism before invoking the original function. Verify lock requirements, boundary conditions and actual write extent for the local runtime before trying a similar change. One successful retest leaves intermittent faults possible.

The next build used full guest optimization, lower diagnostic stack overhead and the runtime's latency-sensitive placement option. It also used four aligned 32-bit writes in eligible resolve shaders. All five one-minute results came from the game surface. No game clock settings were changed.

| ABI | Presentations per minute in order | Combined FPS | Observed game clock change |
|---|---|---:|---|
| x86-64 | 3,313 / 3,349 / 2,816 | 52.66 | 510 match seconds in 68.32 real seconds |
| ARM64 translated on x86-64 | 2,162 / 1,891 | 33.78 | 164 match seconds in 68.94 real seconds |

The previous translated sample advanced just 77 match seconds in 70.29 real seconds. The new clock progressed 2.17 times faster but reached only 32% of the x86-64 pace in these intervals. Unequal scenes and multiple concurrent changes limit causal conclusions. Normal GPU work still included around 20 pass endings per frame. The slow x86-64 sample included blocks of 65–67 resolves and 1,120–1,216 draws per frame. Identify these blocks before blaming a specific shader. Collect timestamps at the GPU and compare the same transition with one change at a time. Re-test on physical ARM64 hardware before extrapolating.

## Projects to consult

Use project-specific examples as hypotheses. Check the revision and license before adapting implementation code. Read the title's own configuration, callable functions, native imports, renderer and runtime pins before transferring a technique.

- [FIFA Street](https://github.com/dzakyraf/fifastreet2012-recomp) for secondary modules and callback discovery.
- [Pinyon Shift](https://github.com/arcanite24/pinyon-shift) and [Lavender Shift](https://github.com/arcanite24/lavender-shift) for SDK kit layout, native renderer assumptions and workloads.
- [Dark Souls II](https://github.com/Lazaer-YZY/ds2-sotfs-recomp) for timing and wait investigations.
- [Black Ops III](https://github.com/yassinsolim/bo3-recomp) and [NFS Carbon](https://github.com/codepdbh/NFS-CARBON-360-ANDROID-RECOMP) for comparing Android packaging approaches and their project-specific dependencies.

A different tool such as XenonRecomp can have a different manifest, generated ABI and runtime contract. Match the entire toolchain, then prove a small test before adapting a larger translation.
