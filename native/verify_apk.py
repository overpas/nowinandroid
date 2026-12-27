"""Verify the release APK, bundled demo assets and Android Native entry points."""

import argparse
import os
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

ABIS = {
    "arm64-v8a": ("aarch64-linux-android", "AArch64", 64),
    "armeabi-v7a": ("arm-linux-androideabi", "ARM", 32),
    "x86": ("i686-linux-android", "Intel 80386", 32),
    "x86_64": ("x86_64-linux-android", "X86-64", 64),
}
SDK = Path(os.environ.get("ANDROID_HOME") or os.environ["ANDROID_SDK_ROOT"])
NDK = Path(os.environ.get("ANDROID_NDK_HOME", SDK / "ndk/29.0.14206865"))
(LLVM,) = [p for p in (NDK / "toolchains/llvm/prebuilt").iterdir() if (p / "sysroot").is_dir()]
TOOLS = SDK / "build-tools/36.0.0"


def run(*args):
    return subprocess.check_output(args, text=True)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_library(lib, abi, vulkan=False):
    triple, machine, bits = ABIS[abi]
    elf = run(LLVM / "bin/llvm-readelf", "-lWhd", "--dyn-syms", lib)
    require(f"ELF{bits}" in elf and machine in elf, f"Wrong ELF for {abi}")
    require("TEXTREL" not in elf, f"Text relocations in {abi}")
    loads = [int(x.split()[-1], 16) for x in elf.splitlines() if x.strip().startswith("LOAD ")]
    require(loads and min(loads) >= 16384, f"Bad alignment in {abi}")
    for entry in ("ANativeActivity_onCreate", "Nia_onCreateSoftware"):
        require(
            re.search(rf"FUNC\s+GLOBAL\s+DEFAULT\s+\d+ {entry}\b", elf),
            f"Missing {entry} in {abi}",
        )

    vk_symbol = re.search(r"FUNC\s+GLOBAL\s+DEFAULT\s+\d+ Nia_onCreateVulkan\b", elf)
    require(bool(vk_symbol) == vulkan, f"Unexpected Vulkan entry point configuration on {abi}")
    require("[libvulkan.so]" not in elf, f"Vulkan loader must be optional on {abi}")

    # Check every strong import against the NDK stubs at minSdk, including 32-bit ABIs.
    available = set()
    for dependency in re.findall(r"\(NEEDED\).*?\[([^]/]+)\]", elf):
        library = LLVM / "sysroot/usr/lib" / triple / "24" / dependency
        symbols = run(
            LLVM / "bin/llvm-nm", "--dynamic", "--defined-only", "--format=posix", library
        )
        available.update(line.split()[0].split("@")[0] for line in symbols.splitlines() if line)
    needed = {s.split("@")[0] for s in re.findall(r"GLOBAL\s+DEFAULT\s+UND\s+(\S+)", elf)}
    require(
        needed and needed <= available, f"Missing API 24 symbols on {abi}: {needed - available}"
    )
    print(f"  {abi}, {len(needed)} strong imports, 16 KiB aligned")


def verify(path, services, abis, software, vulkan=False):
    run(TOOLS / "apksigner", "verify", path)
    run(TOOLS / "zipalign", "-c", "-P", "16", "4", path)
    manifest = run(TOOLS / "aapt2", "dump", "xmltree", "--file", "AndroidManifest.xml", path)
    require(
        "android.app.NativeActivity" in manifest and "android.app.lib_name" in manifest,
        "Missing NativeActivity manifest",
    )
    entry = "Nia_onCreateSoftware" if software else "ANativeActivity_onCreate"
    if vulkan:
        entry = "Nia_onCreateVulkan"
    require("android.app.func_name" in manifest and entry in manifest, "Wrong renderer entry point")
    require(
        re.search(r"android:hasCode\([^)]*\)=" + str(services).lower(), manifest), "Wrong hasCode"
    )
    require(re.search(r"android:minSdkVersion\([^)]*\)=24", manifest), "Wrong minSdk")
    with zipfile.ZipFile(path) as apk, tempfile.TemporaryDirectory() as directory:
        names = set(apk.namelist())
        require(apk.testzip() is None and len(names) == len(apk.namelist()), "Invalid ZIP")
        dex = {n for n in names if n.endswith(".dex")}
        require(dex == ({"classes.dex"} if services else set()), "Unexpected DEX payload")
        if services:
            code = apk.read("classes.dex")
            for adapter in ("Accessibility", "Autofill", "Back", "Drag", "Editor"):
                require(f"/Compose{adapter};".encode() in code, f"Missing {adapter} callback")
        fixture = Path(__file__).resolve().parents[1] / "core/network/src/main/assets"
        for filename in ("news.json", "topics.json"):
            (asset,) = [n for n in names if n.endswith("/files/" + filename)]
            require(apk.read(asset) == (fixture / filename).read_bytes(), f"Wrong {filename}")
        libraries = {n for n in names if n.endswith(".so")}
        require(
            libraries == {f"lib/{abi}/libnia.so" for abi in abis},
            f"Unexpected libraries {libraries}",
        )
        print(f"{path.name}, {path.stat().st_size / 2**20:.2f} MiB, {len(dex)} DEX")
        lib = Path(directory) / "libnia.so"
        for abi in abis:
            lib.write_bytes(apk.read(f"lib/{abi}/libnia.so"))
            verify_library(lib, abi, vulkan)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--no-services", action="store_true")
    renderer = parser.add_mutually_exclusive_group()
    renderer.add_argument("--software", action="store_true")
    renderer.add_argument("--vulkan", action="store_true")
    parser.add_argument("--abi", choices=["all", *ABIS], default="arm64-v8a")
    args = parser.parse_args()
    verify(args.apk, not args.no_services, ABIS if args.abi == "all" else [args.abi], args.software, args.vulkan)
