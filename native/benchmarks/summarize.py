"""Render the tables from a completed run. Only Python's standard library is required."""

import csv
import json
import random
import statistics
import sys
from pathlib import Path

APPS = {
    "stock": "Fork",
    "control": "JVM control",
    "native": "Native GL",
    "raster": "Native raster",
    "baseline": "Previous GL",
    "optimized": "Updated GL",
    "worker": "Previous threaded GL",
    "compact": "New GL",
    "small": "Size-optimized GL",
    "vulkan": "Native Vulkan",
}
COMPARISONS = {"native", "raster", "optimized", "compact", "small", "vulkan"}
STARTUP = {
    "displayed_ms": "Initial display (ms)",
    "fully_drawn_ms": "Fully drawn (ms)",
    "pss_kib": "PSS (MiB)",
    "rss_kib": "RSS (MiB)",
}
SCROLL = {
    "fps": "Presented frames/s",
    "first_frame_ms": "First presentation after touch (ms)",
    "interval_p50_ms": "Median frame gap (ms)",
    "interval_p95_ms": "95th percentile frame gap (ms)",
    "cpu_ms_per_s": "App CPU (ms/s)",
    "cpu_ms_per_frame": "App CPU per presentation (ms)",
}


def paired(left, right):
    """Median within-round difference and percentile interval resampling whole rounds."""
    if not left or len(left) != len(right):
        raise ValueError("Each round needs a result for both apps")
    delta = [a - b for a, b in zip(left, right)]
    rng = random.Random(42)
    estimates = sorted(statistics.median(rng.choices(delta, k=len(delta))) for _ in range(10000))
    return f"{statistics.median(delta):+.1f} [{estimates[249]:+.1f}, {estimates[9749]:+.1f}]"


def read_trials(path, apps, rounds):
    with path.open() as file:
        rows = list(csv.DictReader(file))
    n = len(apps)
    if rounds < 1 or len(rows) != n * rounds:
        raise ValueError(f"Unpaired or incomplete trials in {path}")
    data = {app: [] for app in apps}
    for i in range(rounds):
        group = rows[i * n : (i + 1) * n]
        if {row["app"] for row in group} != set(apps):
            raise ValueError(f"Missing or duplicate app in round {i + 1} of {path}")
        for order, row in enumerate(group, 1):
            if (int(row["round"]), int(row["order"])) != (i + 1, order):
                raise ValueError(f"Unexpected trial order in round {i + 1} of {path}")
            data[row["app"]].append(row)
    return data


def table(path, metrics, apps, rounds):
    data = read_trials(path, apps, rounds)
    suffix = "round" if rounds == 1 else "rounds"
    print(f"\n### {path.stem.capitalize()} ({rounds} {suffix})\n")
    if rounds <= 2:
        print("Cells show individual trials in order. This short check is descriptive.\n")
        rows = []
        for metric, label in metrics.items():
            divisor = 1024 if metric.endswith("_kib") else 1
            rows.append(
                [
                    label,
                    *[
                        " / ".join(f"{float(r[metric]) / divisor:.2f}" for r in data[app])
                        for app in apps
                    ],
                ]
            )
        print_table([APPS[app] for app in apps], rows)
        return
    comparisons = [
        (app, other)
        for i, app in enumerate(apps)
        if app in COMPARISONS
        for other in apps[:i]
    ]
    medians = []
    deltas = []
    for metric, label in metrics.items():
        divisor = 1024 if metric.endswith("_kib") else 1
        values = {app: [float(row[metric]) / divisor for row in data[app]] for app in apps}
        medians.append([label, *[f"{statistics.median(values[app]):.1f}" for app in apps]])
        deltas.append([label, *[paired(values[a], values[b]) for a, b in comparisons]])
    print_table([APPS[app] for app in apps], medians)
    if comparisons:
        print()
        print_table([f"{APPS[a]} − {APPS[b]}" for a, b in comparisons], deltas)


def print_table(labels, rows, *, first="Metric"):
    print(f"| {first} | " + " | ".join(labels) + " |")
    print("|---|" + "---:|" * len(labels))
    for row in rows:
        print("| " + " | ".join(row) + " |")


def scroll_detail(directory, scenario, apps, rounds):
    """Report independent thread medians and pooled intervals for the renderer comparison."""
    def by_app(name):
        with (directory / name).open() as stream:
            raw = [row for row in csv.DictReader(stream) if row["scenario"] == scenario]
        grouped = {app: [row for row in raw if row["app"] == app] for app in apps}
        for rows in grouped.values():
            if sorted(int(row["round"]) for row in rows) != list(range(1, rounds + 1)):
                raise ValueError(f"Incomplete or duplicate {scenario} results in {name}")
        return grouped

    threads = by_app("threads.csv")
    pacing = by_app("pacing.csv")
    rows = []
    for key, label in (("main", "Main"), ("render", "Render worker"), ("other", "Other")):
        metric = f"{key}_cpu_ms_per_frame"
        times = [statistics.median(float(row[metric]) for row in threads[app]) for app in apps]
        rows.append([f"{label} CPU per presentation (ms)", *[f"{value:.2f}" for value in times]])
    gaps = []
    for app in apps:
        total = sum(int(r["gaps"]) for r in pacing[app])
        over = sum(int(r["gaps_over_25_ms"]) for r in pacing[app])
        gaps.append(f"{over}/{total} ({100 * over / total:.2f}%)")
    rows.append(["Pooled gaps over 25 ms", *gaps])
    note = " Previous GL submits on the main thread." if "baseline" in apps else ""
    print(f"\nThread medians are independent.{note}\n")
    print_table([APPS[app] for app in apps], rows)


def main_cpu_after_buffer(visit, drags, main_ms_per_frame):
    """Estimate scheduled main CPU per second of drag time after the first buffer of each drag."""
    ms = float(visit["active_ms"]) - sum(float(row["first_buffer_ms"]) for row in drags)
    frames = int(visit["frames"])
    cpu = main_ms_per_frame * frames - sum(float(row["main_cpu_to_buffer_ms"]) for row in drags)
    # The exported per-frame and per-drag times are rounded to 0.001 ms, active time to 0.01 ms.
    tolerance = 0.0005 * (frames + 2 * len(drags)) + 0.005
    if ms <= 0 or not -tolerance <= cpu <= ms + tolerance:
        raise ValueError("Inconsistent main CPU or drag duration after first buffer")
    return 1000 * min(ms, max(0, cpu)) / ms


def response_detail(directory, scenario, apps, rounds):
    """Keep the same experimental unit as the main scrolling table."""
    with (directory / "response.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["scenario"] == scenario]
    trials = read_trials(directory / f"{scenario}.csv", apps, rounds)
    samples = {app: [] for app in apps}
    for app, visits in trials.items():
        for visit in visits:
            group = [r for r in rows if r["app"] == app and r["round"] == visit["round"]]
            if sorted(int(r["drag"]) for r in group) != list(range(1, int(visit["gestures"]) + 1)):
                raise ValueError(f"Expected every drag once for {app} {scenario} round {visit['round']}")
            first = statistics.median(float(r["first_presentation_ms"]) for r in group)
            if abs(first - float(visit["first_frame_ms"])) > 0.006:
                raise ValueError(f"First presentation does not match the {scenario} trial")
            samples[app].append(group)
    if len(rows) != sum(len(group) for groups in samples.values() for group in groups):
        raise ValueError(f"Unexpected {scenario} response data")

    def summarize(app, metric):
        values = [statistics.median(float(r[metric]) for r in group) for group in samples[app]]
        return f"{statistics.median(values):.1f}"

    print("\nFirst events after touch down, median of per-trial medians in ms.")
    print("Events can reflect a press or an independent update. Each row is measured separately.\n")
    metrics = {
        "first_move_ms": "First MOVE sent to activity",
        "first_buffer_ms": "First activity buffer available",
        "first_presentation_ms": "First display presentation",
        "main_cpu_to_buffer_ms": "Main thread CPU until first buffer",
    }
    print_table([APPS[app] for app in apps], [
        [label, *[summarize(app, key) for app in apps]] for key, label in metrics.items()
    ])

    if rounds <= 2 or not (directory / "threads.csv").exists():
        return
    with (directory / "threads.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["scenario"] == scenario]
    main = {(r["app"], r["round"]): float(r["main_cpu_ms_per_frame"]) for r in rows}
    expected = {(app, visit["round"]) for app in apps for visit in trials[app]}
    if len(main) != len(rows) or set(main) != expected:
        raise ValueError(f"Missing or duplicate thread samples for {scenario}")
    print("\nMain thread CPU after each drag's first buffer, per second of remaining drag time.\n")
    rates = {
        app: [
            main_cpu_after_buffer(visit, group, main[app, visit["round"]])
            for visit, group in zip(trials[app], samples[app])
        ] for app in apps
    }
    print_table([APPS[app] for app in apps], [
        ["Remaining CPU (ms/s)", *[f"{statistics.median(rates[app]):.1f}" for app in apps]]
    ])
    if "control" in apps and len(apps) > 1:
        others = [app for app in apps if app != "control"]
        before = {
            app: [statistics.median(float(r["main_cpu_to_buffer_ms"]) for r in group)
                  for group in samples[app]] for app in apps
        }
        print()
        print_table([f"{APPS[app]} − JVM control" for app in others], [
            ["Until first buffer (ms)", *[paired(before[a], before["control"]) for a in others]],
            ["Remaining CPU (ms/s)", *[paired(rates[a], rates["control"]) for a in others]],
        ])


def memory_detail(directory, apps):
    path = directory / "memory-check.csv"
    with path.open() as stream:
        reader = csv.DictReader(stream)
        # The original four-app study used this filename for a one-off PSS
        # breakdown reported separately in PIXEL_9.md. It has no drag pairs.
        if reader.fieldnames == ["app", "total_pss_kib", "graphics_pss_kib", "non_graphics_pss_kib"]:
            samples = list(reader)
            if sorted(r["app"] for r in samples) != sorted(apps) or any(
                int(r["total_pss_kib"]) != int(r["graphics_pss_kib"]) + int(r["non_graphics_pss_kib"])
                for r in samples
            ):
                raise ValueError(f"Invalid original memory check in {path}")
            return
    data = read_trials(path, apps, len(apps))
    print("\n### Separate returning-feed memory check\n")
    count = "Three" if len(apps) == 3 else str(len(apps))
    print(f"{count} visits per build. Each cell shows median MiB before and after two drags.\n")
    rows = []
    for key, label in (("pss", "PSS"), ("graphics", "Graphics"), ("native_heap", "Native heap")):
        values = []
        for app in apps:
            samples = []
            for prefix in ("before", "after"):
                column = f"{prefix}_{key}_kib"
                median = statistics.median(int(row[column]) for row in data[app]) / 1024
                samples.append(f"{median:.1f}")
            values.append(" → ".join(samples))
        rows.append([label, *values])
    print_table([APPS[app] for app in apps], rows)


def sequence_pss(app, trial):
    expected = [(i, 0) for i in range(0, 25, 2)] + [(24, 1)]
    if [(int(row["drags"]), int(row["rested"])) for row in trial] != expected:
        raise ValueError(f"Incomplete or disordered memory samples for {app}")
    return [int(row["pss_kib"]) / 1024 for row in trial]


def memory_sequence(directory, apps):
    with (directory / "memory-sequence.csv").open() as stream:
        samples = list(csv.DictReader(stream))
    series = {}
    for app in apps:
        trial = [row for row in samples if row["app"] == app]
        series[app] = sequence_pss(app, trial)
    print("\n### Sustained scrolling, one process per build\n")
    print("PSS in MiB sampled after each pair of drags. The last sample adds 10 idle seconds.\n")
    print_table([APPS[app] for app in apps], [
        [label, *[f"{series[app][i]:.1f}" for app in apps]]
        for i, label in ((0, "Before"), (1, "2 drags"), (6, "12 drags"), (12, "24 drags"), (13, "Rested"))
    ])


def memory_pair(directory, apps):
    with (directory / "memory-pair.csv").open() as stream:
        samples = list(csv.DictReader(stream))
    if len(apps) != 2 or len(samples) != 56:
        raise ValueError("Expected four visits with 14 memory samples apiece")
    rows = []
    for i, app in enumerate([*apps, *reversed(apps)]):
        trial = samples[i * 14:(i + 1) * 14]
        position = (i // 2 + 1, i % 2 + 1, app)
        if any((int(r["round"]), int(r["order"]), r["app"]) != position for r in trial):
            raise ValueError("Expected both build orders in the paired memory check")
        pss = sequence_pss(app, trial)
        rows.append([f"{i + 1}. {APPS[app]}", *[f"{pss[j]:.1f}" for j in (0, 1, 6, 12, 13)]])
    print("\n### Repeated memory visits in both orders\n")
    print("Each row shows PSS in MiB in a fresh process. Rest adds 10 idle seconds.\n")
    print_table(["Before", "2 drags", "12 drags", "24 drags", "After rest"], rows, first="Visit")


def report(directory):
    device = json.loads((directory / "device.json").read_text())
    apps = [app for app in APPS if app in device["packages"]]
    print("## Measurements\n")
    print("Tables with more than two rounds show medians. Short checks show each trial.")
    print("Lower is better for all metrics except presented frames per second.")
    if (
        COMPARISONS.intersection(apps)
        and len(apps) > 1
        and any(n > 2 for n in device["rounds"].values())
    ):
        print("Differences are medians of within-round differences with a 95% bootstrap")
        print("interval in brackets. These can differ from subtraction of group medians.")
    print()
    print("| Installed base APK | Size (MiB) |")
    print("|---|---:|")
    for app in apps:
        print(f"| {APPS[app]} | {device['packages'][app]['apk_bytes'] / 2**20:.2f} |")
    for name, rounds in device["rounds"].items():
        metrics = SCROLL if name in ("feed", "interests") else STARTUP
        table(directory / f"{name}.csv", metrics, apps, rounds)
        if metrics is SCROLL and (directory / "threads.csv").exists() and (directory / "pacing.csv").exists():
            scroll_detail(directory, name, apps, rounds)
        if metrics is SCROLL and (directory / "response.csv").exists():
            response_detail(directory, name, apps, rounds)
    if (directory / "memory-check.csv").exists():
        memory_detail(directory, apps)
    if (directory / "memory-sequence.csv").exists():
        memory_sequence(directory, apps)
    if (directory / "memory-pair.csv").exists():
        memory_pair(directory, list(device["packages"]))


if __name__ == "__main__":
    report(Path(sys.argv[1]))
