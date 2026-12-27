"""Small adb helpers shared by the release smoke test and the comparison runner."""

import os
import re
import subprocess
import time
from xml.etree import ElementTree

BASE = "com.google.samples.apps.nowinandroid"
APPS = {
    "stock": f"{BASE}.demo/{BASE}.MainActivity",
    "control": f"{BASE}.jvmcontrol/.MainActivity",
    "native": f"{BASE}.nativedemo/android.app.NativeActivity",
    "raster": f"{BASE}.nativedemo.raster/android.app.NativeActivity",
}
TOPICS = ("Headlines", "UI", "Compose")


def package(app):
    return APPS[app].split("/")[0]


def adb(*args, stdin=None):
    result = subprocess.run(
        ["adb", *map(str, args)], input=stdin, stdout=subprocess.PIPE, check=True, timeout=120
    )
    return result.stdout.decode().strip()


def shell(command):
    return adb("shell", command)


def stop(app):
    shell(f"am force-stop {package(app)}")


def start(app, drop_pages=False):
    stop(app)
    if drop_pages:
        # Same Android 12+ page-cache operation used by MacrobenchmarkScope.
        shell("setprop perf.drop_caches 3")
        for _ in range(50):
            time.sleep(0.05)
            if shell("getprop perf.drop_caches") == "0":
                break
        else:
            raise RuntimeError("The kernel page cache did not reset")
    result = shell(
        f"am start -W -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -n {APPS[app]}"
    )
    fields = dict(re.findall(r"^(\w+): (.+)$", result, flags=re.MULTILINE))
    if fields.get("Status") != "ok" or fields.get("LaunchState") != "COLD":
        raise RuntimeError(result)
    return fields


def reset(app):
    pkg = package(app)
    if shell(f"pm clear {pkg}") != "Success":
        raise RuntimeError(f"Cannot reset {pkg}. Is the release APK installed?")
    if app == "stock":
        shell(f"pm grant {pkg} android.permission.POST_NOTIFICATIONS")


def center(node):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", node["bounds"]))
    return (x1 + x2) // 2, (y1 + y2) // 2


def tap(node):
    x, y = center(node)
    shell(f"input tap {x} {y}")


class Screen:
    def __init__(self, app):
        path = f"/data/local/tmp/nia-window-{os.getpid()}.xml"
        self.xml = shell(
            f"trap 'rm -f {path}' EXIT; uiautomator dump {path} >/dev/null && cat {path}"
        )
        tree = ElementTree.fromstring(self.xml)
        nodes = [node for node in tree.iter("node") if node.get("package") == package(app)]
        self.nodes = [node.attrib for node in nodes]
        # HWUI can put the label in a child of the checkable element. The native
        # adapter typically puts it directly on the checked node.
        self.checked = {
            label.get("text").strip() or label.get("content-desc")
            for node in nodes
            if node.get("checked") == "true"
            for label in node.iter("node")
        }

    def contains(self, text):
        return any(text in (n["text"].strip(), n["content-desc"]) for n in self.nodes)

    def find(self, text):
        for node in self.nodes:
            if node["text"].strip() == text or node["content-desc"] == text:
                return node
        labels = [n["text"] or n["content-desc"] for n in self.nodes]
        raise RuntimeError(f"Expected {text!r} on screen. Found {list(filter(bool, labels))}")

    def tap(self, text):
        tap(self.find(text))


def wait_for(app, *labels, attempts=4):
    for attempt in range(attempts):
        try:
            screen = Screen(app)
            for label in labels:
                screen.find(label)
            return screen
        except (RuntimeError, subprocess.CalledProcessError, ElementTree.ParseError):
            if attempt == attempts - 1:
                raise
            time.sleep(0.5)


def seed_feed(app):
    screen = wait_for(app, *TOPICS, "Done")
    for topic in TOPICS:
        screen.tap(topic)
        time.sleep(0.25)
    screen = wait_for(app, "Bookmark", *TOPICS)
    if not screen.checked.issuperset(TOPICS):
        raise RuntimeError(f"Expected all three topics to be checked. Found {screen.checked}")
    return screen
