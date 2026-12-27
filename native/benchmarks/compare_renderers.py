"""Compare versions of the same native package against the matched JVM build.

Only installs into vacant test package names. A replacement or cleanup requires a
match against the previously installed APK's hash. Run from the Android bridge on
a single unlocked, English-language phone, as described in README.md.
"""

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import time
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile

import compare
import device
import scroll

DISTRIBUTIONS = Path(__file__).resolve().parents[1] / "build/distributions"
BUILDS = {
    "control": ("control", "NowInAndroid-jvm-control.apk"),
    "baseline": ("native", "NowInAndroid-native-arm64.apk"),
    "optimized": ("native", "NowInAndroid-native-arm64-optimized.apk"),
}
ALL_BUILDS = {
    **BUILDS,
    "worker": BUILDS["optimized"],
    "compact": ("native", "NowInAndroid-native-arm64-compact.apk"),
    "small": ("native", "NowInAndroid-native-arm64-small.apk"),
    "vulkan": ("native", "NowInAndroid-native-arm64-vulkan.apk"),
}


def apk_info(label, path, aapt):
    app = ALL_BUILDS[label][0]
    package = device.package(app)
    manifest = subprocess.check_output([aapt, "dump", "badging", path], text=True)
    if not re.search(rf"^package: name='{re.escape(package)}'", manifest, re.MULTILINE):
        raise ValueError(f"Expected package {package} in {path}")
    result = {
        "app": app,
        "package": package,
        "apk_bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    if app == "native":
        result["renderer"] = {"baseline": "looper", "vulkan": "vulkan"}.get(label, "worker")
        tree = subprocess.check_output(
            [aapt, "dump", "xmltree", "--file", "AndroidManifest.xml", path], text=True,
        )
        entry = "Nia_onCreateVulkan" if label == "vulkan" else "ANativeActivity_onCreate"
        if entry not in tree:
            raise ValueError(f"Expected native entry point {entry} in {path}")
        with ZipFile(path) as apk:
            for entry in ("lib/arm64-v8a/libnia.so", "classes.dex"):
                result[entry] = hashlib.sha256(apk.read(entry)).hexdigest()
    return result


def installed_hash(app):
    result = device.shell(f"pm path {device.package(app)} || true")
    if not result:
        return None
    path = result.removeprefix("package:")
    if not re.fullmatch(r"/data/app/[A-Za-z0-9=~_./+-]+/base.apk", path):
        raise RuntimeError(f"Expected a single base APK for {app}")
    return device.shell(f"sha256sum {path}").split()[0]


def require_owned(app, owned):
    if installed_hash(app) != owned.get(app):
        raise RuntimeError(f"Refusing to change an existing or replaced {device.package(app)}")


def install(path, info, owned):
    app = info["app"]
    require_owned(app, owned)
    if owned.get(app) == info["sha256"]:
        return
    flags = ["-r"] if app in owned else []
    if "Success" not in device.adb("install", *flags, path):
        raise RuntimeError(f"Could not install {path}")
    owned[app] = info["sha256"]
    require_owned(app, owned)


def environment():
    """Abort a phone run if the screen or thermal state no longer permits comparison."""
    state = device.shell(
        "dumpsys window policy | grep 'showing='; dumpsys power | grep 'mWakefulness='; "
        "dumpsys thermalservice | grep 'Thermal Status'; "
        "dumpsys battery | grep -E 'level:|temperature:'; settings get global low_power"
    )
    if "showing=false" not in state or "mWakefulness=Awake" not in state:
        raise RuntimeError("Keep the phone awake and unlocked during the benchmark")
    thermal = int(re.search(r"Thermal Status: (\d+)", state)[1])
    if thermal > 1 or state.splitlines()[-1] != "0":
        raise RuntimeError("Check thermal throttling and Battery Saver")
    return dict(
        thermal_status=thermal,
        battery_percent=int(re.search(r"(?m)^\s*level: (\d+)", state)[1]),
        battery_c=int(re.search(r"temperature: (-?\d+)", state)[1]) / 10,
    )


def memory_snapshot(app):
    report = device.shell(f"dumpsys meminfo {device.package(app)}")
    fields = {"pss_kib": "TOTAL PSS", "graphics_kib": "Graphics", "native_heap_kib": "Native Heap"}
    result = {}
    for field, category in fields.items():
        match = re.search(rf"(?m)^\s*{category}:\s+(\d+)", report)
        if not match:
            raise RuntimeError(f"Missing {category} for {app}")
        result[field] = int(match[1])
    return result


def memory_visit(app, display, cycles=1, *, vulkan=False):
    """Record one process as it scrolls the same feed and then rests."""
    width, height = map(int, re.findall(r"(\d+)x(\d+)", display)[-1])
    x, top, bottom = width // 2, round(height * 0.28), round(height * 0.74)
    package = device.package(app)
    if device.shell(f"cmd package compile -f -m speed {package}") != "Success":
        raise RuntimeError(f"Cannot compile {package}")
    try:
        device.start(app)
        compare.verify_content(app, "returning")
        time.sleep(3)
        samples = [memory_snapshot(app)]
        for _ in range(cycles):
            if cycles > 1:
                focus = device.shell("dumpsys window | grep 'mCurrentFocus=' | head -1")
                if f"{package}/" not in focus:
                    raise RuntimeError(f"Lost focus on {package}")
            device.shell(
                f"input swipe {x} {bottom} {x} {top} 850; sleep 0.8; "
                f"input swipe {x} {top} {x} {bottom} 850; sleep 1"
            )
            samples.append(memory_snapshot(app))
        if cycles > 1:
            time.sleep(10)
            samples.append(memory_snapshot(app))
        device.wait_for(app, "For you", "Bookmark")
        if vulkan:
            verify_vulkan(app)
        return samples
    finally:
        device.stop(app)


def check_memory(output, display, select, builds=BUILDS):
    """One balanced rotation per revision, independent of the timed measurements."""
    labels = list(builds)
    with (output / "memory-check.csv").open("x", newline="") as stream:
        writer = None
        for index in range(len(labels)):
            for pos, label in enumerate(labels[index:] + labels[:index], 1):
                state = environment()
                select(label)
                before, after = memory_visit(ALL_BUILDS[label][0], display, vulkan=label == "vulkan")
                record = dict(round=index + 1, order=pos, app=label, **state)
                for prefix, sample in (("before", before), ("after", after)):
                    record.update({f"{prefix}_{key}": value for key, value in sample.items()})
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=record, lineterminator="\n")
                    writer.writeheader()
                writer.writerow(record)
                stream.flush()
                print("memory", record, flush=True)


def check_sustained_memory(output, display, select, builds=BUILDS, *, memory_pair=False):
    """Keep exploratory sequences separate from the timed trials."""
    cycles = 12
    if memory_pair:
        if len(builds) != 2:
            raise ValueError("Select exactly two builds for paired memory visits")
        visits = [*builds, *reversed(builds)]
        filename = "memory-pair.csv"
    else:
        visits = list(reversed(builds))
        filename = "memory-sequence.csv"
    with (output / filename).open("x", newline="") as stream:
        writer = None
        for visit, label in enumerate(visits):
            state = environment()
            select(label)
            samples = memory_visit(ALL_BUILDS[label][0], display, cycles, vulkan=label == "vulkan")
            position = dict(round=visit // 2 + 1, order=visit % 2 + 1) if memory_pair else {}
            for i, sample in enumerate(samples):
                record = dict(**position, app=label, drags=2 * min(i, cycles), rested=int(i > cycles),
                              **state, **sample)
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=record, lineterminator="\n")
                    writer.writeheader()
                writer.writerow(record)
            stream.flush()
            print(label, "PSS in KiB", [sample["pss_kib"] for sample in samples], flush=True)


def verify_vulkan(app):
    """Require positive driver evidence from this process, including on startup-only visits."""
    pid = device.shell(f"pidof {device.package(app)}")
    if not pid.isdecimal():
        raise RuntimeError("Could not identify the Vulkan process")
    messages = device.shell(f"logcat -d --pid={pid} -s Skiko:I")
    if "Vulkan frame presented" not in messages or "falling back" in messages.lower():
        raise RuntimeError("Vulkan did not present a frame or the app switched renderer")


def run(paths, packages, output, rounds, memory_check=False, sustained_memory=False, *, memory_pair=False):
    labels = list(packages)
    if set(paths) != set(labels):
        raise ValueError("Each build needs a matching APK path")
    if memory_pair:
        if len(labels) != 2 or any(p["app"] != "native" for p in packages.values()):
            raise ValueError("Select two native builds for the memory-only comparison")
    elif "control" not in labels or len(labels) < 2:
        raise ValueError("Select the matched JVM control and at least one native build")
    if len({p["sha256"] for p in packages.values()}) != len(labels):
        raise ValueError("Use distinct APKs for each build")
    initial = labels[0] if memory_pair else next(label for label in reversed(labels) if label != "control")
    owned = {}
    apps = ["native"] if memory_pair else ["control", "native"]

    def select(label):
        install(paths[label], packages[label], owned)

    for app in apps:
        require_owned(app, owned)
    environment()
    output.mkdir(parents=True, exist_ok=False)
    try:
        select(initial)
        if not memory_pair:
            select("control")
        info = compare.metadata(apps)
        info["packages"] = packages
        info["rounds"] = {} if memory_pair else dict.fromkeys(("feed", "interests", "returning"), rounds)
        (output / "device.json").write_text(json.dumps(info, indent=2) + "\n")
        if memory_pair:
            require_owned("native", owned)
            compare.prepare(apps, "returning")
            check_sustained_memory(output, info["display"], select, labels, memory_pair=True)
            return
        with ExitStack() as stack:
            writers = {}
            env = stack.enter_context((output / "environment.csv").open("x", newline=""))
            conditions = csv.DictWriter(
                env, lineterminator="\n",
                fieldnames=("scenario", "round", "app", "thermal_status", "battery_percent", "battery_c"),
            )
            conditions.writeheader()
            scenarios = {"scroll": ("feed", "interests"), "returning": ("returning",)}
            for state, screens in scenarios.items():
                install(paths[initial], packages[initial], owned)
                for app in apps:
                    require_owned(app, owned)
                compare.prepare(apps, state)
                for number, order in enumerate(compare.orders(labels, rounds), 1):
                    for pos, label in enumerate(order, 1):
                        environment()
                        install(paths[label], packages[label], owned)
                        app = packages[label]["app"]
                        package = device.package(app)
                        if device.shell(f"cmd package compile -f -m speed {package}") != "Success":
                            raise RuntimeError(f"Cannot compile {package}")
                        device.start(app)
                        compare.verify_content(app, state)
                        device.stop(app)
                        for screen in screens:
                            state_before = environment()
                            require_owned(app, owned)
                            try:
                                if state == "scroll":
                                    trace = output / f"{screen}-{number:02}-{label}.pftrace"
                                    metrics = compare.scrolling(
                                        app, screen, trace, info["display"], packages[label].get("renderer")
                                    )
                                else:
                                    metrics = compare.startup(app, screen)
                                if label == "vulkan":
                                    verify_vulkan(app)
                            finally:
                                device.stop(app)
                            row = dict(round=number, order=pos, app=label, **metrics)
                            if screen not in writers:
                                path = output / f"{screen}.csv"
                                stream = stack.enter_context(path.open("x", newline=""))
                                writer = csv.DictWriter(stream, fieldnames=row, lineterminator="\n")
                                writer.writeheader()
                                writers[screen] = writer, stream
                            writer, stream = writers[screen]
                            writer.writerow(row)
                            stream.flush()
                            conditions.writerow(dict(scenario=screen, round=number, app=label, **state_before))
                            env.flush()
                            print(screen, row, flush=True)

        if memory_check:
            check_memory(output, info["display"], select, labels)
        if sustained_memory:
            check_sustained_memory(output, info["display"], select, labels)
    finally:
        for app, digest in owned.items():
            if installed_hash(app) == digest:
                print(device.adb("uninstall", device.package(app)), flush=True)
            else:
                print(f"Skipped cleanup for changed package {device.package(app)}", flush=True)
    scroll.replay(output, output / "pacing.csv", output / "threads.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--builds", nargs="+", choices=ALL_BUILDS, default=list(BUILDS))
    for name, (_, filename) in ALL_BUILDS.items():
        parser.add_argument(f"--{name}", type=Path, default=DISTRIBUTIONS / filename)
    parser.add_argument("--rounds", type=int)
    parser.add_argument("--expect-model", help="Refuse other devices before installing test packages")
    parser.add_argument("--memory-check", action="store_true", help="Sample PSS before and after drags")
    parser.add_argument("--sustained-memory", action="store_true", help="Track PSS over 24 drags and idle")
    parser.add_argument("--memory-pair", action="store_true",
                        help="Only repeat the 24-drag memory test with two native builds in both orders")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--install-test-apks", action="store_true", required=True)
    args = parser.parse_args()
    if args.memory_pair and (args.rounds is not None or args.memory_check or args.sustained_memory):
        parser.error("--memory-pair runs by itself, with two fixed orders")
    if args.rounds is None:
        args.rounds = 8 if len(args.builds) == 4 else 6
    if args.rounds < 1:
        parser.error("Round count must be positive")
    sdk = Path(os.environ.get("ANDROID_HOME") or os.environ["ANDROID_SDK_ROOT"])
    aapt = sdk / "build-tools/36.0.0/aapt2"
    if len(set(args.builds)) != len(args.builds):
        parser.error("Choose each build only once")
    paths = {key: getattr(args, key) for key in args.builds}
    packages = {key: apk_info(key, path, aapt) for key, path in paths.items()}
    if args.expect_model and device.shell("getprop ro.product.model") != args.expect_model:
        parser.error(f"Expected {args.expect_model}")
    run(paths, packages, args.output, args.rounds, args.memory_check, args.sustained_memory,
        memory_pair=args.memory_pair)
