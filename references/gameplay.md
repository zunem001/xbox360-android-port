# Gameplay integration

## Graphics

Start with the runtime's reference backend and a known framebuffer test. Record the physical device, driver, supported extensions, formats, limits, sample counts, swapchain size, queue family and presentation mode. Enable validation in a diagnostic configuration and preserve the original error. Keep release performance samples separate.

Trace guest draw submission, shader translation, descriptor update, render target, EDRAM resolve, texture invalidation, upload, submission and presentation. If the screen is black, establish the last stage with nonzero progress. A present callback can still be a black image. Hash, store and validate captured SPIR-V using spirv-val for the actual Vulkan target and the enabled layout options. Include shader translation flags and source hash in cache keys. Invalidate incompatible caches on revision changes.

For missing crowds or UI, compare working and failing captures. Track the first skipped draw or unsupported texture format. Check source and destination format, channel order, endian modes, pitch, swizzle, gamma, depth, tile address, rectangle origin, MSAA selector and scale. Compare a CPU reference with the shader on boundary pixels and odd-size edges. For 4-bit channels verify every nibble position with distinct colors. Recheck a full scene with the feature enabled.

Separate the number of copies, render-pass ends, barrier calls, dispatched workgroups and actual GPU durations. Use timestamps when supported. Avoid implicit readback to time a draw. Batch descriptors only when backing arrays remain stable until submission. Merge memory requests within a page only if validity is preserved. Keep all read-after-write and overlapping-write dependencies. A fast lane must check every precondition on the CPU and obey the same contract in the shader. Use fallback processing for partial words, unsupported formats, scaling and multisample averaging. Treat any skipped resolve, corruption or stale resource as grounds to revert the optimization.

## Audio and input

Open a real audio stream and record sample format, channels, device rate and buffer size. Keep decode and file I/O off audio callbacks. Feed a bounded queue and record overflow, underrun, RMS and peak. Distinguish the startup count from increments during play. Verify actual sound during menu, commentary and gameplay with a permitted capture. Muted audio or a periodic callback alone is inadequate. If the intro stutters, compare decode speed, timestamps, sound clock, skip behavior and the guest state transition. Preserve source clips.

Map controller IDs, button down and up, dead zones, axis ranges and analog triggers. Record an injected pass or menu change with the input timestamp, subsequent guest poll and visible result. Test real hardware if available. Use pointer IDs for multi-touch. Clear held controls on disconnect, loss of focus and ACTION_CANCEL. Ensure touch overlays can be hidden for capture and never intercept system navigation unexpectedly.

## Local and private import

For each supported revision compute a trusted allowlist of paths, offsets, sizes and SHA-256 values from the user's data. Never copy a path supplied by a ZIP or disc directory directly into app storage. An Android file picker should request read access through ACTION_OPEN_DOCUMENT. Work with streams because a document provider may not expose a path. Avoid requiring broad storage permissions.

For a matching private backup, ask the approved destination and account before an upload. Avoid including assets in the skill, source repository or CI logs. Verify repository visibility, uploaded sizes and digests, then test reconstruction. Use restricted authentication for each user. Never put a shared token in an APK. Prefer a scoped, expiring credential or authorized server flow. Keep credentials off logs and disk, follow HTTPS asset redirects without forwarding Authorization, enforce size and hash pins and support cancellation. Validate range offsets before resuming partial responses.

Budget storage for permanent data, staging and caches. On first install, validate the separate executable if needed, stream each asset to a fresh app-private location, compute digests as bytes arrive, close and mark the new files read-only, then publish by a same-volume directory rename. On failure discard only owned staging files. On an existing installation offer a source check without overwriting user files. Cover cold setup, cancellation, process death, low space, wrong edition, broken network, revoked access, truncated archive and a second launch. Test a real Android import separately from a desktop parser test.
