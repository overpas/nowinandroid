"""Run the installed release APKs on an idle English-language Android device."""

import argparse
import csv
import itertools
import json
import random
import re
import time
from pathlib import Path

import scroll
from device import (
    APPS,
    TOPICS,
    package,
    reset,
    seed_feed,
    shell,
    start,
    stop,
    wait_for,
)


def orders(apps, rounds):
    rng = random.Random(42)
    if len(apps) == 4 and rounds in (4, 8):
        # Short four-app runs use a Williams design. Each app occupies every
        # position once and follows each of the other apps once per four rounds.
        labels = list(apps)
        rng.shuffle(labels)
        for block in range(rounds // 4):
            if block:
                labels[0], labels[1] = labels[1], labels[0]
            for first in rng.sample(range(4), 4):
                yield tuple(labels[(first + offset) % 4] for offset in (0, 1, 3, 2))
        return
    # Long runs use every possible order once per block.
    orders = list(itertools.permutations(apps))
    for i in range(rounds):
        if i % len(orders) == 0:
            rng.shuffle(orders)
        yield orders[i % len(orders)]


def metadata(apps):
    device = {
        prop: shell(f"getprop {prop}")
        for prop in (
            "ro.build.fingerprint",
            "ro.product.cpu.abi",
            "ro.build.version.sdk",
            "debug.hwui.renderer",
        )
    }
    device.update(
        model=shell("getprop ro.product.model"),
        soc=shell("getprop ro.soc.model"),
        egl=shell("getprop ro.hardware.egl"),
        display=shell("wm size; wm density"),
        graphics=shell("dumpsys SurfaceFlinger | grep -E 'GLES:|Name: Mali-' | head -1").strip(),
        animation_scale=shell("settings get global animator_duration_scale"),
        refresh_period_ns=int(shell("dumpsys SurfaceFlinger --latency | head -1")),
        page_size=int(shell("getconf PAGE_SIZE")),
        cpus=shell("cat /sys/devices/system/cpu/possible"),
        packages={},
    )
    native_files = (f"lib/{device['ro.product.cpu.abi']}/libnia.so", "classes.dex")
    for app in apps:
        pkg = package(app)
        path = shell(f"pm path {pkg}").removeprefix("package:")
        if not path.endswith("/base.apk") or "\n" in path:
            raise RuntimeError(f"Install a single APK for {pkg} before running this benchmark")
        device["packages"][app] = {
            "package": pkg,
            "apk_bytes": int(shell(f"stat -c %s {path}")),
            "sha256": shell(f"sha256sum {path}").split()[0],
        }
        if app in ("native", "raster"):
            for item in native_files:
                digest = shell(f"set -o pipefail; unzip -p {path} {item} | sha256sum").split()[0]
                device["packages"][app][item] = digest
    if "native" in apps and "raster" in apps:
        for item in native_files:
            if device["packages"]["native"][item] != device["packages"]["raster"][item]:
                raise RuntimeError(f"The two renderer builds have different {item}")
    return device


def seed_stock():
    # The demo worker reads APK assets, yet it waits for a validated network. On the
    # offline test device ask JobScheduler to run this one job outside measurement.
    screen = wait_for("stock", "Done")
    if screen.contains(TOPICS[0]):
        return
    pkg = package("stock")
    jobs = shell(f"dumpsys jobscheduler {pkg}")
    ids = re.findall(
        rf"^ +JOB androidx\.work\.systemjobscheduler:[^/]+/(\d+): .*#DelegatingWorker#.*{re.escape(pkg)}/",
        jobs,
        re.MULTILINE,
    )
    if len(ids) != 1:
        raise RuntimeError(f"Expected the demo sync worker, found {ids}")
    shell(f"cmd jobscheduler run -f -n androidx.work.systemjobscheduler {pkg} {ids[0]}")
    wait_for("stock", *TOPICS)


def verify_content(app, state):
    if state in ("returning", "scroll"):
        labels = (*TOPICS, "Done") if state == "scroll" else ("For you",)
        screen = wait_for(app, "Bookmark", *labels)
        if state == "returning" and screen.contains("Done"):
            raise RuntimeError(f"Onboarding was not dismissed in {app}")
        if state == "scroll" and not screen.checked.issuperset(TOPICS):
            raise RuntimeError(f"Missing topic selections in {app}")
        # Native accessibility merges the card's title, date and summary.
        if not any("The new Google Pixel Watch is here" in n["text"] for n in screen.nodes):
            raise RuntimeError(f"Unexpected first article in {app}")
    else:
        screen = wait_for(app, *TOPICS, "Done")
        if screen.contains("Bookmark"):
            raise RuntimeError(f"Unexpected subscriptions in {app}")
    return screen


def prepare(apps, state):
    for app in apps:
        reset(app)
        if shell(f"cmd package compile -f -m speed {package(app)}") != "Success":
            raise RuntimeError(f"ART compilation failed for {app}")
        start(app)
        if app == "stock":
            seed_stock()
        if state in ("scroll", "returning"):
            screen = seed_feed(app)
            if state == "returning":
                screen.tap("Done")
        verify_content(app, state)
        # Let initial sync, database setup and preference writes complete.
        time.sleep(2)
        start(app)
        verify_content(app, state)
        stop(app)
        print(f"Verified {app} {state}", flush=True)


def startup(app, scenario):
    shell("input keyevent HOME")
    time.sleep(0.7)
    since = float(shell("date +%s.%N"))
    launch = start(app, drop_pages=scenario == "cold")
    displayed = int(launch["TotalTime"])
    time.sleep(3)
    info = shell(f"dumpsys meminfo {package(app)}")
    # Keep unrelated activity logs on the device.
    logs = shell(
        f"logcat -d -v epoch -s ActivityTaskManager:I | grep -F 'Fully drawn {package(app)}/' || true"
    )
    metrics = launch_metrics(app, displayed, info, logs, since)
    # Check content after all measurements, since a displayed empty screen is insufficient.
    verify_content(app, scenario)
    return metrics


def launch_metrics(app, displayed, info, logs, since):
    memory = re.search(r"TOTAL PSS:\s+(\d+)\s+TOTAL RSS:\s+(\d+)", info)
    report = re.compile(
        rf"^\s*([\d.]+).*Fully drawn {re.escape(package(app))}/.*?: \+(?:(\d+)s)?(?:(\d+)ms)?$"
    )
    matches = [
        m for line in logs.splitlines() if (m := report.match(line)) and float(m[1]) >= since
    ]
    if not memory or len(matches) != 1:
        raise RuntimeError(f"Missing or ambiguous launch metrics for {app}, since {since}")
    match = matches[0]
    full = 1000 * int(match[2] or 0) + int(match[3] or 0)
    return {
        "displayed_ms": displayed,
        "fully_drawn_ms": full,
        "pss_kib": int(memory[1]),
        "rss_kib": int(memory[2]),
    }


def scrolling(app, scenario, path, display, expected_renderer=None):
    start(app)
    screen = verify_content(app, "scroll")
    interests = scenario == "interests"
    if interests:
        screen.tap("Interests")
        wait_for(app, "Accessibility")
    width, height = map(int, re.findall(r"(\d+)x(\d+)", display)[-1])
    x, top, bottom = width // 2, round(height * 0.28), round(height * 0.74)
    down = f"input swipe {x} {bottom} {x} {top} 850"
    up = f"input swipe {x} {top} {x} {bottom} 850"

    # Warm layout and scrolling, return to the top, then measure only the active drags.
    shell(f"{down}; sleep 0.8; input swipe {x} {top} {x} {bottom} 420; sleep 1")
    first = "Accessibility" if interests else "Headlines"
    marker = "Follow interest" if interests else "Bookmark"
    # Inertial scrolling sometimes leaves the warm list partway down. Only
    # scroll the current app's list, and require its first item before tracing.
    for _ in range(3):
        if wait_for(app, marker).contains(first):
            break
        print(f"Returning {app} {scenario} to the top before capture", flush=True)
        shell(f"input swipe {x} {top} {x} {bottom} 300; sleep 1")
    else:
        wait_for(app, first, marker)
    cycles = 3 if interests else 1
    scroll.capture(path, [down, "sleep 0.8", up, "sleep 0.8"] * cycles)
    # Fling distance varies. Require the top row before capture, then confirm
    # that the same list is still visible without prescribing its final offset.
    if interests:
        wait_for(app, "Interests", "Follow interest")
    else:
        wait_for(app, "For you", "Bookmark")
    if expected_renderer:
        return scroll.analyze(path, app, cycles * 2, expected_renderer=expected_renderer)
    return scroll.analyze(path, app, cycles * 2)


def run(args):
    device = metadata(args.apps)
    device["rounds"] = {
        name: args.scrolls if name in ("feed", "interests") else args.startups
        for name in args.scenarios
    }
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    (out / "device.json").write_text(json.dumps(device, indent=2) + "\n")
    state = None
    for scenario in args.scenarios:
        required = "onboarding" if scenario == "cold" else scenario
        if scenario in ("feed", "interests"):
            required = "scroll"
        if state != required:
            prepare(args.apps, required)
        # Only the last app is primed after a cache drop. Prepare all apps again
        # before measuring onboarding with the kernel cache left intact.
        state = None if scenario == "cold" else required
        rounds = device["rounds"][scenario]
        with (out / f"{scenario}.csv").open("w", newline="") as file:
            writer = None
            for i, order in enumerate(orders(args.apps, rounds), 1):
                for j, app in enumerate(order, 1):
                    path = out / f"{scenario}-{i:02}-{app}.pftrace"
                    if required == "scroll":
                        metrics = scrolling(app, scenario, path, device["display"])
                    else:
                        metrics = startup(app, scenario)
                    stop(app)
                    row = dict(round=i, order=j, app=app, **metrics)
                    if writer is None:
                        writer = csv.DictWriter(file, fieldnames=row.keys(), lineterminator="\n")
                        writer.writeheader()
                    writer.writerow(row)
                    file.flush()
                    print(scenario, row, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reset-test-data",
        required=True,
        action="store_true",
        help="Clear data of the selected Now in Android packages",
    )
    parser.add_argument("--apps", choices=APPS, nargs="+", default=["stock", "control", "native"])
    scenarios = ["onboarding", "returning", "feed", "interests"]
    parser.add_argument(
        "--scenarios",
        choices=["cold", *scenarios],
        nargs="+",
        default=scenarios,
        help="The extra cold scenario drops the device page cache before each launch",
    )
    parser.add_argument("--startups", type=int, default=24)
    parser.add_argument("--scrolls", type=int, default=12)
    parser.add_argument(
        "--output", type=Path, required=True, help="New directory for CSVs and traces"
    )
    options = parser.parse_args()
    if min(options.startups, options.scrolls) < 1:
        parser.error("Round counts must be positive")
    for items in (options.apps, options.scenarios):
        if len(items) != len(set(items)):
            parser.error("Select each app and scenario only once")
    run(options)
