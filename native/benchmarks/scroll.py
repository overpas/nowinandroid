"""Collect the same SurfaceFlinger and scheduler metrics for HWUI and NativeActivity."""

import argparse
import csv
import itertools
import json
import math
import os
import statistics
from pathlib import Path

from device import APPS, adb, package, shell
from perfetto.trace_processor import TraceProcessor
from summarize import read_trials

TRACE_CONFIG = b"""
buffers: { size_kb: 32768 fill_policy: RING_BUFFER }
data_sources: { config { name: "android.surfaceflinger.frametimeline" } }
data_sources: { config { name: "linux.process_stats" process_stats_config { scan_all_processes_on_start: true } } }
data_sources: { config { name: "linux.ftrace" ftrace_config {
  atrace_categories: "gfx"
  atrace_categories: "input"
  ftrace_events: "sched/sched_switch"
  ftrace_events: "sched/sched_process_exit"
  ftrace_events: "task/task_newtask"
  ftrace_events: "task/task_rename"
} } }
duration_ms: 30000
"""


def capture(path, gestures):
    remote = f"/data/misc/perfetto-traces/nia-{os.getpid()}.pftrace"
    pid = int(
        adb(
            "shell",
            "perfetto",
            "--background-wait",
            "-c",
            "-",
            "--txt",
            "-o",
            remote,
            stdin=TRACE_CONFIG,
        )
    )
    try:
        shell("; ".join(["sleep 0.4", *gestures, "sleep 0.8"]))
    finally:
        # Finalize this session and flush the file. The duration also caps abandoned traces.
        shell(f"kill -TERM {pid} && while [ -d /proc/{pid} ]; do sleep 0.1; done")
    try:
        adb("pull", remote, path)
    finally:
        shell(f"rm -f {remote}")


def percentile(values, fraction):
    """Nearest rank, for a non-empty population."""
    return sorted(values)[math.ceil(len(values) * fraction) - 1]


def native_swaps(pkg):
    # ART can rename the GL worker, so also accept a swap carrying the
    # NativeActivity buffer queue. Exclude HWUI and unrelated EGL helpers.
    return f"""
        SELECT th.utid, th.tid = p.pid AS direct FROM slice s
        JOIN thread_track t ON t.id = s.track_id
        JOIN thread th USING (utid) JOIN process p USING (upid)
        WHERE p.name = '{pkg}' AND s.name = 'eglSwapBuffers' AND (
            th.tid = p.pid OR th.name = 'SkikoRender'
            OR (th.name != 'RenderThread' AND EXISTS (
                SELECT 1 FROM descendant_slice(s.id) d
                WHERE instr(d.name, 'VRI[NativeActivity]') > 0
            ))
        )
    """


def native_vulkan_queues(pkg):
    # The Vulkan worker is the only native path that submits a NativeActivity
    # window buffer off the looper without an enclosing EGL swap. ART can rename
    # the worker, so require the actual window and exclude HWUI and GL.
    return f"""
        SELECT DISTINCT th.utid FROM slice s
        JOIN thread_track t ON t.id = s.track_id
        JOIN thread th USING (utid) JOIN process p USING (upid)
        WHERE p.name = '{pkg}' AND th.tid != p.pid AND th.name != 'RenderThread'
          AND s.name = 'queueBuffer'
          AND EXISTS (
              SELECT 1 FROM descendant_slice(s.id) d WHERE instr(d.name, 'VRI[NativeActivity]') > 0
          )
          AND NOT EXISTS (
              SELECT 1 FROM ancestor_slice(s.id) a WHERE a.name = 'eglSwapBuffers'
          )
    """


def native_renderer(tp, pkg):
    """Identify a single native rendering path, rejecting mixed or missing evidence."""
    path_events = f"""
        WITH gl AS ({native_swaps(pkg)}), vk AS ({native_vulkan_queues(pkg)})
        SELECT (SELECT COUNT(*) FROM gl) AS swaps,
               (SELECT SUM(direct) FROM gl) AS direct,
               (SELECT COUNT(*) FROM vk) AS vk_workers,
               COUNT(*) AS unlocks
        FROM slice s
        JOIN thread_track t ON t.id = s.track_id
        JOIN thread th USING (utid) JOIN process p USING (upid)
        WHERE p.name = '{pkg}' AND s.name = 'unlock' AND th.tid = p.pid
    """
    renderer = next(iter(tp.query(path_events)))
    if renderer.vk_workers:
        return "vulkan" if not renderer.unlocks and not renderer.swaps else None
    if renderer.unlocks and not renderer.swaps:
        return "raster"
    if renderer.swaps and not renderer.unlocks:
        if renderer.direct == renderer.swaps:
            return "looper"
        if not renderer.direct:
            return "worker"
    return None


def cpu_by_thread(tp, pkg, app, events):
    """Sum app scheduler slices clipped to [down, up) for each gesture."""
    windows = ", ".join(
        f"({down.ts}, {up.ts})" for down, up in zip(events[::2], events[1::2])
    )
    if app in ("native", "raster"):
        render = f"""t.utid IN (
            SELECT utid FROM ({native_swaps(pkg)}) WHERE NOT direct
            UNION SELECT utid FROM ({native_vulkan_queues(pkg)})
        )"""
    else:
        render = "t.name = 'RenderThread'"
    query = f"""
        WITH gestures(start, end) AS (VALUES {windows})
        SELECT start, CASE WHEN t.tid = p.pid THEN 'main'
                           WHEN {render} THEN 'render' ELSE 'other' END AS kind,
               SUM(MIN(s.ts + s.dur, end) - MAX(s.ts, start)) AS cpu
        FROM sched_slice s JOIN thread t USING (utid) JOIN process p USING (upid)
        JOIN gestures ON s.ts < end AND s.ts + s.dur > start
        WHERE p.name = '{pkg}' AND s.dur > 0
        GROUP BY start, kind
    """
    totals = dict(main=0, render=0, other=0)
    seen = set()
    for row in tp.query(query):
        totals[row.kind] += row.cpu
        seen.add(row.start)
    if len(seen) != len(events) // 2:
        raise RuntimeError(f"No app CPU time for a gesture in {pkg}")
    return totals


def first_buffers(tp, app, events):
    """Locate the first MOVE and app buffer callback after each DOWN on the Pixel 9."""
    pkg = package(app)
    activity = APPS[app].rsplit(".", 1)[-1]
    moves = [row.ts for row in tp.query(f"""
        SELECT ts FROM slice
        WHERE name GLOB 'publishMotionEvent(* {pkg}/*action=MOVE)' ORDER BY ts
    """)]
    buffers = [row.ts for row in tp.query(f"""
        SELECT s.ts FROM slice s
        JOIN thread_track t ON t.id = s.track_id
        JOIN thread th USING (utid) JOIN process p USING (upid)
        WHERE p.name = '{pkg}' AND s.name GLOB 'onFrameAvailable - VRI*'
          AND instr(s.name, 'VRI[{activity}]') > 0
          AND EXISTS (SELECT 1 FROM ancestor_slice(s.id) a WHERE a.name = 'queueBuffer')
        ORDER BY s.ts
    """)]
    result = []
    for i, (down, up) in enumerate(zip(events[::2], events[1::2]), 1):
        # Preserve buffers before the first MOVE. A press or independent update can
        # cause a presentation without scrolling. This is a timing proxy only.
        move = next((ts for ts in moves if down.ts <= ts < up.ts), None)
        buffer = next((ts for ts in buffers if down.ts <= ts < up.ts), None)
        if move is None or buffer is None:
            raise RuntimeError(f"Missing MOVE or activity buffer for {pkg}, drag {i}")
        cpu = next(iter(tp.query(f"""
            SELECT SUM(MIN(s.ts + s.dur, {buffer}) - MAX(s.ts, {down.ts})) AS ns
            FROM sched_slice s JOIN thread t USING (utid) JOIN process p USING (upid)
            WHERE p.name = '{pkg}' AND t.tid = p.pid AND s.dur > 0
              AND s.ts < {buffer} AND s.ts + s.dur > {down.ts}
        """))).ns
        result.append(dict(
            drag=i, first_move_ms=round((move - down.ts) / 1e6, 3),
            first_buffer_ms=round((buffer - down.ts) / 1e6, 3),
            main_cpu_to_buffer_ms=round((cpu or 0) / 1e6, 3),
        ))
    return result


def analyze(path, app, gesture_count, *, pacing=None, threads=None, expected_renderer=None, response=None):
    pkg = package(app)
    with TraceProcessor(trace=str(path)) as tp:
        loss = list(
            tp.query(
                "SELECT name FROM stats WHERE severity IN ('data_loss', 'error') AND value > 0"
            )
        )
        if loss:
            raise RuntimeError(f"Incomplete trace {path}: {[row.name for row in loss]}")

        if app in ("native", "raster"):
            renderer = native_renderer(tp, pkg)
            expected = ("looper", "worker", "vulkan") if app == "native" else ("raster",)
            if renderer not in expected or (expected_renderer and renderer != expected_renderer):
                raise RuntimeError(f"Unexpected rendering path {renderer} for {app} in {path}")

        # InputDispatcher timestamps the actual events sent to this activity. adb includes
        # its own setup time, and time between gestures includes fling and idle frames.
        input_events = f"""
            SELECT ts, name GLOB '*action=DOWN)' AS down FROM slice
            WHERE name GLOB 'publishMotionEvent(* {pkg}/*'
              AND (name GLOB '*action=DOWN)' OR name GLOB '*action=UP)')
            ORDER BY ts
        """
        events = list(tp.query(input_events))
        if [row.down for row in events] != [1, 0] * gesture_count:
            raise RuntimeError(f"Missing or unexpected input in {path}")

        # NativeActivity doesn't supply HWUI's app FrameTimeline. Match a buffer on the
        # measured layer to its parent SurfaceFlinger commit and the corresponding
        # *display* frame. Count only completed presentations and deduplicate commits.
        # Android 17 prefixes the activity layer with VRI- on the Pixel 9.
        presentations = f"""
            WITH commits AS (
              SELECT DISTINCT CAST(substr(c.name, 8) AS INTEGER) AS token
              FROM slice s CROSS JOIN ancestor_slice(s.id) c
              WHERE (s.name GLOB 'setBuffer {pkg}/* - hasBuffer=true'
                     OR s.name GLOB 'setBuffer VRI-{pkg}/* - hasBuffer=true')
                AND c.name GLOB 'commit [0-9]*'
            )
            SELECT DISTINCT a.ts + a.dur AS presented
            FROM commits c JOIN actual_frame_timeline_slice a
              ON a.display_frame_token = c.token AND a.layer_name IS NULL
            WHERE a.dur > 0 AND a.present_type IN ('Early Present','On-time Present','Late Present')
            ORDER BY presented
        """
        frames = [row.presented for row in tp.query(presentations)]

        intervals = []
        first = []
        total_ns = count = 0
        for down, up in zip(events[::2], events[1::2]):
            start, end = down.ts, up.ts
            times = [t for t in frames if start <= t < end]
            if len(times) < 2:
                raise RuntimeError(f"No measurable scrolling during gesture in {path}")
            total_ns += end - start
            count += len(times)
            first.append((times[0] - start) / 1e6)
            intervals.extend((b - a) / 1e6 for a, b in itertools.pairwise(times))
        if response is not None:
            for detail, delay in zip(first_buffers(tp, app, events), first, strict=True):
                response.append(dict(**detail, first_presentation_ms=round(delay, 3)))
        totals = cpu_by_thread(tp, pkg, app, events)
        cpu_ns = sum(totals.values())
        if threads is not None:
            for kind, ns in totals.items():
                threads[f"{kind}_cpu_ms_per_frame"] = round(ns / 1e6 / count, 3)

        if pacing is not None:
            # Keep the threshold explicit. At 60 Hz, 25 ms falls midway
            # between one and two display periods. Other rates need context.
            periods = tp.query("""
                SELECT MIN(c.value) AS low, MAX(c.value) AS high
                FROM counter c JOIN counter_track t ON t.id = c.track_id
                WHERE t.name GLOB 'VSP-period *' AND c.value > 0
            """)
            period = next(iter(periods))
            pacing.update(
                gaps=len(intervals),
                gaps_over_25_ms=sum(ms > 25 for ms in intervals),
                vsp_period_min_ns=period.low,
                vsp_period_max_ns=period.high,
            )

    return {
        "gestures": gesture_count,
        "active_ms": round(total_ns / 1e6, 2),
        "frames": count,
        "fps": round(count * 1e9 / total_ns, 2),
        "first_frame_ms": round(statistics.median(first), 2),
        "interval_p50_ms": round(statistics.median(intervals), 2),
        "interval_p95_ms": round(percentile(intervals, 0.95), 2),
        "cpu_ms_per_s": round(cpu_ns * 1000 / total_ns, 2),
        "cpu_ms_per_frame": round(cpu_ns / 1e6 / count, 2),
    }


def replay(directory, pacing_csv=None, threads_csv=None, response_csv=None):
    """Check the CSVs against the retained local traces without touching a device."""
    device = json.loads((directory / "device.json").read_text())
    apps = list(device["packages"])
    gap_rows = []
    thread_rows = []
    response_rows = []
    for scenario, gestures in (("feed", 2), ("interests", 6)):
        if scenario not in device["rounds"]:
            continue
        trials = read_trials(directory / f"{scenario}.csv", apps, device["rounds"][scenario])
        for app, rows in trials.items():
            for row in rows:
                path = directory / f"{scenario}-{int(row['round']):02}-{app}.pftrace"
                detail = {} if pacing_csv else None
                threads = {} if threads_csv else None
                response = [] if response_csv else None
                build = device["packages"][app]
                measurements = analyze(
                    path, build.get("app", app), gestures, pacing=detail, threads=threads,
                    expected_renderer=build.get("renderer"), response=response,
                )
                for key, value in measurements.items():
                    if value != float(row[key]):
                        raise ValueError(f"{path} has {key}={value}, CSV has {row[key]}")
                if detail:
                    gap_rows.append(dict(scenario=scenario, round=row["round"], app=app, **detail))
                if threads:
                    thread_rows.append(dict(scenario=scenario, round=row["round"], app=app, **threads))
                for drag in response or []:
                    response_rows.append(dict(scenario=scenario, round=row["round"], app=app, **drag))
            print(f"Verified {len(rows)} {app} {scenario} traces", flush=True)
    for path, rows in ((pacing_csv, gap_rows), (threads_csv, thread_rows), (response_csv, response_rows)):
        if not rows:
            continue
        with path.open("x", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=replay.__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--pacing-csv", type=Path, help="New CSV for frame gap counts and display periods"
    )
    parser.add_argument("--threads-csv", type=Path, help="New CSV for per-thread CPU time")
    parser.add_argument("--response-csv", type=Path, help="New CSV for Pixel 9 per-drag response timings")
    args = parser.parse_args()
    replay(args.directory, args.pacing_csv, args.threads_csv, args.response_csv)
