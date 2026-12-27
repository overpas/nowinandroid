"""Exercise the installed APK through the same accessibility surface used to seed benchmarks."""

import argparse
import time

from device import APPS, package, reset, seed_feed, shell, start, stop, wait_for


def check_rotation(app):
    previous = shell("cmd window user-rotation")
    if previous not in ("free", "lock 0"):
        raise RuntimeError("Start with the test device in portrait")
    try:
        shell("cmd window user-rotation lock 1")
        time.sleep(1)
        wait_for(app, "Android Auto", "FOLLOWING", "Interests")
    finally:
        shell(f"cmd window user-rotation {previous}")
        time.sleep(1)


def check_task_restore(app):
    # A force-stop discards the task. Background eviction keeps the instance
    # state that Android supplies to the replacement activity.
    pkg = package(app)
    shell("input keyevent HOME")
    time.sleep(2)
    shell(f"am kill {pkg}")
    for _ in range(20):
        if not shell(f"pidof {pkg} || true"):
            break
        time.sleep(0.25)
    else:
        raise RuntimeError(f"Android did not evict the background process for {app}")
    # Launcher's NEW_TASK | RESET_TASK_IF_NEEDED resumes the existing task.
    shell(
        "am start -W -a android.intent.action.MAIN -c android.intent.category.LAUNCHER"
        f" -f 0x10200000 -n {APPS[app]}"
    )
    wait_for(app, "Accessibility", "FOLLOWING", "Back")
    print(app, "restored the topic detail screen after background eviction", flush=True)


def check(app, rotate):
    reset(app)
    start(app)
    selected = seed_feed(app)
    if selected.contains("Unread"):
        raise RuntimeError("Historical articles should be marked read on first sync")
    selected.tap("Bookmark")
    wait_for(app, "Unbookmark").tap("Done")
    feed = wait_for(app, "Unbookmark")
    if feed.contains("Unread"):
        raise RuntimeError("The full article card still shows historical news as unread")
    if feed.contains("Done"):
        raise RuntimeError("Onboarding was not dismissed")
    feed.tap("Saved")
    wait_for(app, "Unbookmark", "COMPOSE").tap("Unbookmark")
    wait_for(app, "UNDO", "No saved updates").tap("UNDO")
    wait_for(app, "Unbookmark").tap("COMPOSE")
    wait_for(app, "Back", "FOLLOWING").tap("FOLLOWING")
    wait_for(app, "NOT FOLLOWING").tap("NOT FOLLOWING")
    shell("input keyevent BACK")
    wait_for(app, "COMPOSE", "Settings").tap("Interests")
    wait_for(app, "Accessibility").tap("Accessibility")
    wait_for(app, "NOT FOLLOWING").tap("NOT FOLLOWING")
    wait_for(app, "FOLLOWING")
    if rotate:
        check_rotation(app)
    check_task_restore(app)
    wait_for(app, "FOLLOWING").tap("Back")
    print(app, "passed onboarding, bookmark, undo, topic details, follow and back", flush=True)

    wait_for(app, "Settings", "Accessibility").tap("Settings")
    wait_for(app, "Android", "Dark").tap("Android")
    if wait_for(app, "Default").contains("Use Dynamic Color"):
        raise RuntimeError("Android theme did not disable dynamic color")
    wait_for(app, "Default").tap("Default")
    wait_for(app, "Yes").tap("Yes")
    wait_for(app, "Dark").tap("Dark")
    wait_for(app, "Licenses").tap("Licenses")
    wait_for(app, "Skia").tap("Skia")
    wait_for(app, "Skia", "OK").tap("OK")
    wait_for(app, "Compose Multiplatform").tap("OK")
    wait_for(app, "Theme", "OK").tap("OK")
    wait_for(app, "Search").tap("Search")
    wait_for(app, "Back")
    shell("input text kotlin; input keyevent ENTER")
    wait_for(app, "Kotlin", "Updates", "Topics").tap("Clear search text")
    wait_for(app, "Recent searches", "kotlin").tap("Back")
    print(app, "passed theme changes, IME search and history", flush=True)

    start(app)
    restored = wait_for(app, "Unbookmark")
    if restored.contains("Done"):
        raise RuntimeError("Lost onboarding state")
    restored.tap("Saved")
    wait_for(app, "COMPOSE", "Unbookmark").tap("Search")
    wait_for(app, "Recent searches", "kotlin").tap("Clear searches")
    empty = wait_for(app, "Back")
    if empty.contains("Recent searches"):
        raise RuntimeError("History was not cleared")
    empty.tap("Back")
    wait_for(app, "Settings").tap("Settings")
    settings = wait_for(app, "Dark", "Yes")
    if not settings.checked.issuperset(("Yes", "Dark")):
        raise RuntimeError("Theme preferences did not survive restart")
    settings.tap("OK")
    wait_for(app, "Interests").tap("Interests")
    wait_for(app, "Accessibility").tap("Accessibility")
    wait_for(app, "FOLLOWING")
    stop(app)
    print(app, "passed cold process restart and persistent user state", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset-test-data", required=True, action="store_true")
    parser.add_argument(
        "--apps", choices=("control", "native", "raster"), nargs="+", default=["native", "control"]
    )
    parser.add_argument(
        "--rotate", action="store_true", help="Also rotate the dedicated test device"
    )
    args = parser.parse_args()
    for target in args.apps:
        check(target, args.rotate)
