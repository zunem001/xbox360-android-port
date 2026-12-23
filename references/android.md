# Android build and launch

## Build graph

A typical Android port contains generated PPC bodies, a registration table and import glue, the matched runtime and graphics backend, a JNI host, a launcher and the Android game Activity. Decide which targets may be built once and which depend on a particular title. Runtime headers, translation units, graphics plugin and host must agree on PPC context layout, endianness helpers, page mode, feature macros and ABI. Keep the same C++ standard library across shared objects.

1. Enumerate the generator's source list and verify it exists. Keep startup and module code separate from codegen output. Export explicit registration and image-configuration functions via an unmangled C interface. Give every registered address a callable target. Compare distinct definitions with the registration inventory. A successful link can still omit a weak entry.
2. Use a fresh CMake tree per ABI/configuration. For each target choose a matching kit. A Windows compiler executable belongs on the host. A prebuilt ARM64 runtime cannot serve an x86-64 target. If the kit lacks x86-64, build the matching revision from source for that ABI. Ensure physical page-size options match the compiled runtime. Preserve natural types for mapped guest pointers and explicit byte swapping.
3. Prove a tiny link first. A representative invocation for a project that already supplies CMake targets follows. Adapt the kit prefix, target names and API level. Run these commands in a POSIX shell or translate them to the host shell.

```sh
cmake -S native -B build/arm64 -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-33 \
  -DANDROID_STL=c++_shared -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="$KIT"
cmake --build build/arm64 --target game --parallel 4
llvm-readelf -h -l -d build/arm64/libgame.so
llvm-nm -D --defined-only build/arm64/libgame.so
```

Increase jobs only while there is RAM and storage headroom. Collect stdout, stderr and the native exit status before formatting output. For a compile error inspect the first affected generated instruction, runtime header and compile command. For a link error identify the owning import by name and ordinal. Match the precise ABI before adding an adapter. For missing camera hardware, report the documented disconnected-device status with correct output initialization. Never invent behavior for a required dependency.
4. Use -O2 for a speed baseline. Compare -Oz when translator footprint, memory or compile time is limiting. Profile before specializing specific routines. Keep strict aliasing and floating point consistent with generated code. Verify symbols on the unstripped library, then record the build ID and preserve symbols for tombstones. Check PT_LOAD alignment and minimum API, especially for devices using 16 KiB host pages. Guest page size and ELF segment alignment solve different problems.
5. Assemble via the project's Gradle wrapper, for example `./gradlew :app:assembleDebug`. Inspect the actual APK with `apkanalyzer files list` and `apksigner verify --verbose`. Check the expected ABI directory, C++ runtime, native library dependencies, DEX classes and manifest. Hash the APK and compare it with the installed base.apk. Keep signing keys outside source control.

## Inspect the package before installing

From the skill folder, substitute the actual library basenames and target APK path. Repeat the check per ABI and inspect separate splits individually where applicable.

```sh
python -B scripts/apkcheck.py /project/app-debug.apk --abi arm64-v8a --require libgame.so --require libc++_shared.so
zipalign -c -P 16 -v 4 /project/app-debug.apk
apksigner verify --verbose --print-certs /project/app-debug.apk
```

The first command streams a SHA-256 digest and reads bounded ELF headers from the selected ABI without extracting files. Check each `PT_LOAD` and, for stored libraries, the ZIP payload offset. The default is 16 KiB. Use `--page-kib 4` only to label a 4 KiB test. A compressed entry needs an install-time extraction check. Audit the full dependency closure with `llvm-readelf -d`. Compare the signer with the intended build. A package preflight cannot prove that the loader will succeed, the signature is valid or the app handles a device's page size at runtime. The file-extension warnings cover a few obvious data leaks and cannot certify a package safe for publication.

Follow Android's [page-size guidance](https://developer.android.com/guide/practices/page-sizes) and [zipalign verification instructions](https://developer.android.com/tools/zipalign). If the ZIP offset fails while ELF segments pass, check packaging settings. If a segment fails, identify the owning prebuilt or target. Rebuild and sign a fresh package, then retest on the intended page size.

## Bring-up

Use an isolated emulator or authorized device, record its serial and check identity before installation. For example

```sh
adb devices -l
adb -s "$SERIAL" shell getprop ro.build.version.sdk
adb -s "$SERIAL" shell getprop ro.product.cpu.abilist
adb -s "$SERIAL" shell getprop ro.dalvik.vm.native.bridge
adb -s "$SERIAL" shell getconf PAGESIZE
adb -s "$SERIAL" install -r -t app-debug.apk
adb -s "$SERIAL" shell pm path "$PACKAGE"
adb -s "$SERIAL" shell am start -W -n "$PACKAGE/$ACTIVITY"
adb -s "$SERIAL" shell pidof "$PACKAGE"
adb -s "$SERIAL" logcat -d -b crash
```

Record the exact test start time, application PID and historical crash state. Preserve other apps' logs. Use PID and start time to isolate this run. Inspect the package's primaryCpuAbi and runtime ABI. An ARM64 APK on an x86-64 AVD with a native bridge is translated. Include a physical ARM64 device when available. Run like-for-like controls on the same AVD.

Keep JNI_OnLoad short. Move setup and guest execution off the UI thread. Establish canonical game, save, cache and log paths. Mount data read-only. Configure the SDK, initialize memory and exports, load image metadata, register guest functions, create the runtime, establish callbacks and resume the entry thread in the order required by that SDK. Log the status of each stage. The first non-success status is often more useful than the final exception.

Bring up the CPU path separately if surface setup hides import failures. Attach or recreate the Vulkan surface only while valid. Keep UI-thread message dispatch responsive. Avoid blocking on a worker that is synchronously calling the UI. Handle pause, background, recreation, teardown and re-entry. A separate game process can contain a one-shot runtime. Keep saves and settings persistent without relying on process reuse.

## Diagnosing a native crash

Record the build ID, ABI, fault address, operation, registers, thread, first failing guest call and preceding output. Use llvm-addr2line or llvm-objdump with the matching unstripped file and relative PC. A translated crash can show both a bridge frame and an ARM stack. Inspect both. Determine if a guest write crosses a watched page and whether a host callback ran before the store. Notify the SDK about the exact written range under its documented synchronization. Check lock ownership and release before any blocking call or reentrant allocator. Never globally remove page watches or ignore faults. Add boundary tests and repeat the same cold and warm transition.
