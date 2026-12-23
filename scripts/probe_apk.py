"""Package only the synthetic ARM64 NativeActivity. Never install or upload it."""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import zipfile

from apkcheck import inspect_apk
from port import write_json


def package(dest, build, kit, cxx, tools, platform, jdk):
    suffix = ".exe" if os.name == "nt" else ""
    manifest = Path(__file__).resolve().parent / "probe" / "AndroidManifest.xml"
    libs = {"libport_probe.so": build / "libport_probe.so",
            "librexruntime.so": kit / "lib/librexruntime.so",
            "libc++_shared.so": cxx}
    java = jdk / "bin" / ("java" + suffix)
    keytool = jdk / "bin" / ("keytool" + suffix)
    sign = [java, "-jar", tools / "lib/apksigner.jar"]
    aapt = tools / ("aapt2" + suffix)
    align = tools / ("zipalign" + suffix)
    for path in (manifest, *libs.values(), java, keytool, sign[-1], aapt, align, platform):
        if not path.is_file():
            raise ValueError(f"missing prerequisite {path}")
    dest.mkdir(parents=True, exist_ok=False)
    apk = dest / "probe.apk"
    with (dest / "packaging.log").open("xb") as log, tempfile.TemporaryDirectory(dir=dest) as td:
        def run(*cmd, env=None):
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT, env=env)

        raw, aligned, key = [Path(td) / name for name in ("raw.apk", "aligned.apk", "local.p12")]
        run(aapt, "link", "-I", platform, "--manifest", manifest, "-o", raw)
        with zipfile.ZipFile(raw, "a", compression=zipfile.ZIP_STORED) as archive:
            for name, path in libs.items():
                archive.write(path, "lib/arm64-v8a/" + name)
        run(align, "-P", "16", "4", raw, aligned)
        env = dict(os.environ, PORT_PROBE_PASS=secrets.token_urlsafe(24))
        run(keytool, "-genkeypair", "-keystore", key, "-storetype", "PKCS12",
            "-storepass:env", "PORT_PROBE_PASS", "-alias", "localprobe", "-keyalg", "RSA",
            "-keysize", "2048", "-validity", "7", "-dname", "CN=Local Probe", env=env)
        run(*sign, "sign", "--ks", key, "--ks-pass", "env:PORT_PROBE_PASS",
            "--out", apk, aligned, env=env)
        run(*sign, "verify", "--verbose", apk)
        run(align, "-c", "-P", "16", "4", apk)
    result = inspect_apk(apk, "arm64-v8a", libs)
    write_json(dest / "apk.json", result)
    if result["errors"] or result["warnings"]:
        raise ValueError(json.dumps(result["errors"] + result["warnings"]))
    print(f"Verified local synthetic APK {apk}\nSHA-256 {result['sha256']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="unused private package directory")
    for option, help_text in (
        ("build", "CMake activity build directory"), ("kit", "ARM64 SDK root"),
        ("cxx", "ARM64 libc++_shared.so from matching NDK"),
        ("tools", "Android SDK build-tools version directory"),
        ("platform", "path to android-36/android.jar"), ("jdk", "JDK root")):
        parser.add_argument("--" + option, type=Path, required=True, help=help_text)
    args = parser.parse_args()
    package(args.destination, args.build, args.kit, args.cxx, args.tools, args.platform, args.jdk)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError, zipfile.BadZipFile) as err:
        sys.exit(f"probe_apk: {err}")
