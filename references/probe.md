# A small PowerPC program all the way to Android

Use this optional path to isolate a broken toolchain before trying a full title. The supplied programs exercise register arithmetic and a big-endian word load and store. They use no game input. The simpler `runbook.py demo` checks measurement logic and requires only Python.

## What you need

- A trusted host that supports `recompile-tests`, matching headers and Android ARM64 runtime, including the SDK's CMake package and `rex::runtime` target. Check `--version` and `recompile-tests --help`. The tested host was `0.10.0.702-dev.g0c2187cb`. Consult the [kit notes](inputs.md) for the exact revision.
- For Android, the example used NDK 29.0.14206865, CMake 3.31.6, Ninja, JDK, SDK platform 36, Build Tools 36.1.0 and an ARMv8.2-A compatible runtime. Use a matching test device or AVD. Include all prebuilt dependencies. Do not mix host and target SDKs.
- A fresh private directory. Run from the skill folder. These examples use POSIX shell syntax. Supply absolute paths for `HOST` (executable), `KIT` (target kit), `SDK`, `NDK`, `JAVA_HOME` and `CXX_SHARED`. The last is the NDK's `toolchains/llvm/prebuilt/<host>/sysroot/usr/lib/aarch64-linux-android/libc++_shared.so`. Use a trusted CMake and Ninja on PATH.

## 1. Generate and inspect

```sh
P="/project/runs/synthetic-001"
python -B scripts/probe.py "$P" --tool "$HOST"
```

Omit `--tool` to prepare the original .s, .map and big-endian .bin files without execution. For a second attempt choose a new P. With a tool, inspect `command.json`, `output.log`, `result.json` and `generated.json`. Inspect the emitted C++ and both named cases. An exit of zero with an absent function fails the check. The script expects this kit's two function names. If another generator numbers them differently, inspect its declaration header before adapting the harness in your workspace.

| Unit | Input | Expected result |
|---|---|---|
| step | r4 = 31 | r3 = 42 |
| word | r4 = 0x10000, source bytes 01 23 45 67 | r3 = 0x01234567. Copy the four bytes to source + 8. Every other byte is unchanged. |

The supplied [harness](../scripts/probe_main.cpp) calls those two functions directly. It does not initialize an entire game runtime. The generated Catch2 cases can also be inspected independently. For a desktop check use the matching host kit and compile the harness with both `*.functions.cpp` files, the generated include directory and runtime. Use the SDK's required feature definitions and library paths. On the tested Windows kit the executable printed `PASS register arithmetic, big-endian load, store and neighboring bytes`.

## 2. Cross-compile the activity

```sh
cmake -S scripts -B "$P/activity-arm" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-33 \
  -DANDROID_STL=c++_shared -DCMAKE_BUILD_TYPE=Release \
  -DKIT="$KIT" -DPROBE_DIR="$P" -DPROBE_ARM64_EXAMPLE=ON -DPROBE_ACTIVITY=ON
cmake --build "$P/activity-arm" --parallel 3
llvm-readelf -h -d "$P/activity-arm/libport_probe.so"
```

Use the NDK toolchain's `llvm-readelf`. Expect AArch64. Inspect all needed libraries. The [example option](../scripts/CMakeLists.txt) selects the worked kit's ISA, feature macros and guest page mode. Change the settings to match another SDK and hardware. With `PROBE_ACTIVITY=OFF` the target is a standalone executable for a compatible native environment. An x86-64 emulator with a bridge can load the ARM64 activity yet still be unable to run a standalone ARM64 shell program.

## 3. Create a local test APK

```sh
python -B scripts/probe_apk.py "$P/package" \
  --build "$P/activity-arm" --kit "$KIT" --cxx "$CXX_SHARED" \
  --tools "$SDK/build-tools/36.1.0" --platform "$SDK/platforms/android-36/android.jar" \
  --jdk "$JAVA_HOME"
```

The helper links the [manifest](../scripts/probe/AndroidManifest.xml), adds the probe, runtime and C++ library, aligns the archive, signs with a temporary local key and verifies the result. Inspect `packaging.log`, `apk.json` and the printed full-file SHA-256. No upload or installation occurs. The package contains third-party SDK binaries. Keep it private. Each new package uses a different signer. Use a fresh disposable emulator for another build instead of replacing existing installations.

## 4. Run and confirm

Use an authorized disposable test device. Check `adb devices -l` and select its exact serial. Verify that `adb -s "$SERIAL" shell pm path org.portprobe.synthetic` returns no installed path. Record Android release, CPU ABI list, native bridge, page size and current device time. Stop if the serial or package is unexpected.

```sh
adb -s "$SERIAL" install "$P/package/probe.apk"
adb -s "$SERIAL" shell pm path org.portprobe.synthetic
adb -s "$SERIAL" shell dumpsys package org.portprobe.synthetic
adb -s "$SERIAL" shell am start -W -n org.portprobe.synthetic/android.app.NativeActivity
adb -s "$SERIAL" logcat -d -s PortProbe:I AndroidRuntime:E
```

Use `adb -s "$SERIAL" shell sha256sum "$BASE"` with the absolute path after `package:`. Compare with `apk.json`. Check the actual package ABI. The tiny activity finishes immediately. Its only output is a log line. Match PID and device timestamp to this launch and repeat it to confirm a new line.

```text
I PortProbe: PPC fixtures PASS result=0
```

Result 1 indicates an incorrect register value. Result 2 indicates a word-load, store or adjacent-memory discrepancy. On launch failure examine the native loader, signer, runtime dependencies, ABI support and device state. The stateless probe uses no user files or permissions. Its direct-boot capability is specific to this isolated test.

## Scope of the observed result

Two launches produced a pass on an Android 16 API 36 x86-64 AVD with an ARM64 native bridge. That proves these instructions worked through the translated execution path on this configuration. It establishes nothing about a specific game's entry point, renderer, controls, sound, physical ARM64 performance or frame rate. Record the exercise as a fixture.
