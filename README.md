# Xbox 360 builds on Android

An agent skill for moving from authorized inputs to repeatable Android gameplay tests. Start with [SKILL.md](SKILL.md). The [worked example](references/case.md) covers a football title from initial translation errors through a playable stadium match. The examples distinguish a packaged APK, a successful boot, a playable scene and a sustained performance result.

## Install or use from a checkout

An account with read access to this private repository can clone it. For Codex on Windows, use an unused skill directory. If a copy is already installed, inspect its local changes before updating it.

```powershell
gh repo clone zunem001/xbox360-android-port "$HOME/.codex/skills/xbox360-android-port"
```

Open a new session and invoke `$xbox360-android-port`. For another agent, point it at the cloned SKILL.md and give it a separate working directory. Do not copy game inputs into the skill repository.

> Use $xbox360-android-port for the supplied project. Establish the exact revision and original hashes. Continue from the last passing stage. Build for the available device, then test one repeatable scene with normal clock, audio and input. Preserve the baseline. Include original screenshots, exact output, simulation progress and frame-time distributions. Identify failures precisely and verify input integrity again before finishing.

## Where to start

| Current state | Read | Evidence required to advance |
|---|---|---|
| Disc image or loose files | [Input inventory](references/inputs.md) | Matched data tree, authorized unprotected executable, tool versions and source snapshot |
| Branch, import or missing target errors | [Translation](references/translation.md) | Reproducible manifest, clean output folder and registration audit |
| Native compiler, linker or startup problem | [Android](references/android.md) | Symbol inventory, packaged dependencies, installed hash, ABI and startup log |
| Menus, graphics, audio or controls | [Gameplay](references/gameplay.md) | Observable scene progress, input response, image and audio evidence |
| Slowdown or stutter | [Performance](references/performance.md) | Bracketed traces, game time, thread and GPU metrics and a matched control |
| A prior failure looks familiar | [Worked case](references/case.md) | Check the cause against this executable before carrying over any fix |

The helper scripts require Python 3.11 or later and use the standard library. Run these checks from this checkout. The synthetic codegen test deliberately simulates exit code 7 to ensure diagnostics survive a tool failure.

```sh
python -B -m unittest discover -s scripts -v
python scripts/port.py --help
python scripts/framebench.py --help
python scripts/windowbench.py --help
```

The complete port also requires a compatible host recompiler, matching runtime and headers, Android SDK and NDK, a native compiler, a driver and a test device. An ISO alone may be insufficient. This repository includes no game data, generated guest code, access credentials or binary SDK. The workflow preserves protected inputs and does not provide decryption. Every title needs revision-specific validation. A performance goal is achieved only if the measurements support it.
