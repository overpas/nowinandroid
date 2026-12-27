"""Offline checks for the measurements and paired analysis. No adb calls."""

import csv
import itertools
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import compare
import compare_renderers
from code_size import count_symbols
from compare import launch_metrics, orders
from device import APPS
from scroll import TraceProcessor, first_buffers, native_renderer, percentile
from summarize import (
    main_cpu_after_buffer, memory_detail, memory_pair, memory_sequence, paired, read_trials,
    response_detail, scroll_detail, table,
)


class BenchmarkTest(unittest.TestCase):
    def test_code_size_counts_aliases_once_and_ignores_non_code(self):
        lines = [
            "1000 0010 T kfun:androidx.compose.ui#draw()",
            "1000 0010 t kfun:androidx.compose.ui#alias()",
            "1010 0008 t kfun:com.google.samples.apps.nowinandroid#NiaApp()",
            "1018 0008 W helper",
            "1018 0008 t kfun:androidx.compose.ui#bridge()",
            "1020 0004 r literal",
            "1040 0010 T other_section",
        ]
        self.assertEqual(
            count_symbols(lines, 0x1000, 0x30),
            {"compose_kfun": 16, "nia_kfun": 8, "shared_symbols": 8, "unattributed": 16},
        )

    def test_code_size_rejects_truncated_or_ambiguous_symbol_maps(self):
        with self.assertRaisesRegex(ValueError, "unstripped"):
            count_symbols(["1000 0008 T stripped"], 0x1000, 0x20)
        for symbol in ("1004 0008 t overlap", "1018 0010 T out_of_bounds"):
            with self.subTest(symbol=symbol), self.assertRaisesRegex(ValueError, "Overlapping"):
                count_symbols(["1000 0008 t first", symbol], 0x1000, 0x20)

    def test_thread_medians_and_pooled_gap_rates_keep_rounds_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            threads = root / "threads.csv"
            threads.write_text(
                "scenario,round,app,main_cpu_ms_per_frame,render_cpu_ms_per_frame,other_cpu_ms_per_frame\n"
                "feed,2,optimized,3,2,4\nfeed,1,optimized,1,3,2\n"
            )
            (root / "pacing.csv").write_text(
                "scenario,round,app,gaps,gaps_over_25_ms\n"
                "feed,1,optimized,90,0\nfeed,2,optimized,10,1\n"
            )
            with redirect_stdout(StringIO()) as report:
                scroll_detail(root, "feed", ["optimized"], 2)
            self.assertIn("1/100 (1.00%)", report.getvalue())
            self.assertIn("Render worker CPU per presentation (ms) | 2.50", report.getvalue())
            threads.write_text(threads.read_text().replace("feed,2", "feed,1"))
            with self.assertRaises(ValueError):
                scroll_detail(root, "feed", ["optimized"], 2)

    def test_renderer_rounds_swap_only_the_known_native_build_and_remove_test_apps(self):
        self.check_renderer_visits(list(compare_renderers.BUILDS), 6)

    def test_current_builds_check_vulkan_on_each_screen_and_cleanup(self):
        self.check_renderer_visits(["control", "worker", "compact", "vulkan"], 8)

    def test_direct_comparison_runs_only_jvm_and_gl_in_both_orders(self):
        labels = ["control", "compact"]
        schedule = list(orders(labels, 4))
        self.assertEqual(schedule.count(tuple(labels)), 2)
        self.assertEqual(schedule.count(tuple(reversed(labels))), 2)
        self.check_renderer_visits(labels, 4)

    def test_repeated_native_memory_visits_use_both_orders_and_no_timed_launches(self):
        self.check_renderer_visits(["worker", "compact"], 0, pair_only=True)
        self.check_renderer_visits(["compact", "worker"], 0, pair_only=True)

    def test_memory_pair_rejects_a_control_or_extra_build_without_installing(self):
        for names in (["control", "compact"], ["worker"], ["worker", "compact", "small"]):
            packages = {label: {"app": compare_renderers.ALL_BUILDS[label][0]} for label in names}
            with patch.object(compare_renderers, "installed_hash") as probe:
                with self.assertRaisesRegex(ValueError, "two native builds"):
                    compare_renderers.run(dict.fromkeys(names), packages, None, 0, memory_pair=True)
                probe.assert_not_called()

    def test_duplicate_build_fails_before_any_device_access(self):
        packages = {
            label: {"app": compare_renderers.ALL_BUILDS[label][0], "sha256": key}
            for label, key in (("control", "a"), ("worker", "b"), ("compact", "b"))
        }
        with patch.object(compare_renderers, "installed_hash") as probe:
            with self.assertRaisesRegex(ValueError, "distinct APKs"):
                compare_renderers.run(dict.fromkeys(packages), packages, None, 4)
            probe.assert_not_called()

    def check_renderer_visits(self, labels, rounds, *, pair_only=False):
        runner = compare_renderers
        packages = {
            key: {"app": runner.ALL_BUILDS[key][0], "sha256": key} for key in labels
        }
        for label in labels:
            if label != "control":
                packages[label]["renderer"] = {"baseline": "looper", "vulkan": "vulkan"}.get(label, "worker")
        installed = {}

        def adb(command, *args):
            if command == "install":
                label = args[-1]
                app = packages[label]["app"]
                self.assertEqual(args[:-1], ("-r",) if app in installed else ())
                installed[app] = label
            else:
                self.assertEqual(command, "uninstall")
                app = next(a for a in installed if runner.device.package(a) == args[0])
                del installed[app]
            return "Success"

        def scroll_trial(app, screen, trace, display, expected):
            self.assertEqual(expected, packages[installed[app]].get("renderer"))
            return {"apk": installed[app]}

        def confirm_driver(app):
            self.assertEqual(installed[app], "vulkan")

        visits = []

        def memory_visit(app, display, cycles, *, vulkan):
            self.assertEqual((app, cycles, vulkan), ("native", 12, False))
            visits.append(installed[app])
            return [{"pss_kib": 1024 * i} for i in range(14)]

        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(runner, "installed_hash", side_effect=installed.get),
            patch.object(runner, "environment", return_value={"thermal_status": 0}),
            patch.object(runner.device, "adb", side_effect=adb),
            patch.object(runner.device, "shell", return_value="Success"),
            patch.object(runner.device, "start"),
            patch.object(runner.device, "stop"),
            patch.object(compare, "metadata", return_value={"display": "1080x2424"}),
            patch.object(compare, "prepare") as prepare,
            patch.object(compare, "verify_content"),
            patch.object(compare, "startup", side_effect=lambda app, *_: {"apk": installed[app]}),
            patch.object(compare, "scrolling", side_effect=scroll_trial),
            patch.object(runner, "verify_vulkan", side_effect=confirm_driver) as confirm,
            patch.object(runner, "memory_visit", side_effect=memory_visit),
            patch.object(runner.scroll, "replay") as replay,
            redirect_stdout(StringIO()) as log,
        ):
            output = Path(directory) / "run"
            runner.run(dict(zip(labels, labels)), packages, output, rounds, memory_pair=pair_only)
            self.assertEqual(confirm.call_count, rounds * 3 if "vulkan" in labels else 0)
            self.assertFalse(installed)
            if pair_only:
                prepare.assert_called_once_with(["native"], "returning")
                replay.assert_not_called()
                self.assertEqual(visits, labels + labels[::-1])
                self.assertEqual([p.name for p in output.glob("*.csv")], ["memory-pair.csv"])
                memory_pair(output, labels)
                self.assertIn("13.0", log.getvalue())
                with self.assertRaisesRegex(ValueError, "both build orders"):
                    memory_pair(output, labels[::-1])
                return
            self.assertEqual(prepare.call_count, 2)
            replay.assert_called_once_with(output, output / "pacing.csv", output / "threads.csv")
            for screen in ("feed", "interests", "returning"):
                trials = read_trials(output / f"{screen}.csv", labels, rounds)
                for label, rows in trials.items():
                    self.assertEqual([row["apk"] for row in rows], [label] * rounds)
            with (output / "environment.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), len(labels) * rounds * 3)

    def test_renderer_run_rejects_hot_or_locked_phones(self):
        state = (
            "showing=false\nmWakefulness=Awake\nThermal Status: 0\n"
            "  level: 98\n  temperature: 295\n  Capacity level: 5\n0"
        )
        with patch.object(compare_renderers.device, "shell", return_value=state) as shell:
            self.assertEqual(compare_renderers.environment(), {
                "thermal_status": 0, "battery_percent": 98, "battery_c": 29.5,
            })
            for blocked in (state.replace("false", "true"), state.replace("Status: 0", "Status: 2"),
                            state[:-1] + "1"):
                shell.return_value = blocked
                with self.assertRaises(RuntimeError):
                    compare_renderers.environment()

    def test_original_single_memory_sample_stays_separate_from_repeated_visits(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(StringIO()) as out:
            root = Path(directory)
            path = root / "memory-check.csv"
            path.write_text(
                "app,total_pss_kib,graphics_pss_kib,non_graphics_pss_kib\n"
                "native,123,100,23\ncontrol,101,50,51\n"
            )
            memory_detail(root, ["control", "native"])
            self.assertEqual(out.getvalue(), "")
            with self.assertRaisesRegex(ValueError, "original memory"):
                memory_detail(root, ["control"])
            path.write_text(path.read_text().replace("123", "122"))
            with self.assertRaisesRegex(ValueError, "original memory"):
                memory_detail(root, ["control", "native"])

    def test_memory_checks_record_before_and_after_a_drag_in_balanced_order(self):
        runner = compare_renderers
        before = "  Native Heap: 256 384\n  Graphics: 512 512\n  TOTAL PSS: 900 TOTAL RSS: 1500"
        after = before.replace("900", "1234")
        with patch.object(runner.device, "shell", return_value=before):
            self.assertEqual(runner.memory_snapshot("native"), {
                "pss_kib": 900, "graphics_kib": 512, "native_heap_kib": 256,
            })
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(runner, "environment", return_value={"thermal_status": 0}),
            patch.object(runner.device, "shell", side_effect=["Success", before, "", after] * 9),
            patch.object(runner.device, "start"),
            patch.object(runner.device, "stop"),
            patch.object(runner.device, "wait_for"),
            patch.object(compare, "verify_content"),
            patch.object(runner.time, "sleep"),
            patch("builtins.print"),
        ):
            select = Mock()
            runner.check_memory(Path(directory), "1080x2424", select)
            data = read_trials(Path(directory) / "memory-check.csv", list(runner.BUILDS), 3)
            self.assertEqual(select.call_count, 9)
            for rows in data.values():
                self.assertCountEqual([row["order"] for row in rows], ["1", "2", "3"])
                for row in rows:
                    self.assertEqual(row["before_pss_kib"], "900")
                    self.assertEqual(row["after_pss_kib"], "1234")

    def test_memory_sequence_keeps_the_final_resting_sample_separate(self):
        runner = compare_renderers
        snapshots = [{"pss_kib": i + 120} for i in range(14)]
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(runner, "environment", return_value={"thermal_status": 0}),
            patch.object(runner, "memory_visit", return_value=snapshots) as visit,
            redirect_stdout(StringIO()),
        ):
            runner.check_sustained_memory(Path(directory), "1080x2424", Mock())
            self.assertEqual(visit.call_count, 3)
            with (Path(directory) / "memory-sequence.csv").open() as stream:
                records = list(csv.DictReader(stream))
            self.assertEqual(len(records), 42)
            for label in runner.BUILDS:
                rows = [r for r in records if r["app"] == label]
                self.assertEqual([int(r["drags"]) for r in rows], [*range(0, 25, 2), 24])
                self.assertEqual([int(r["rested"]) for r in rows], [0] * 13 + [1])
            with redirect_stdout(StringIO()) as report:
                memory_sequence(Path(directory), list(runner.BUILDS))
            self.assertIn("Rested", report.getvalue())
            with (Path(directory) / "memory-sequence.csv").open("a") as stream:
                stream.write("control,24,1,0,132\n")
            with self.assertRaises(ValueError):
                memory_sequence(Path(directory), list(runner.BUILDS))

    def test_sustained_scroll_stops_if_focus_is_lost(self):
        runner = compare_renderers
        with (
            patch.object(runner.device, "shell", side_effect=["Success", "Another window"]) as shell,
            patch.object(runner.device, "start"),
            patch.object(runner.device, "stop") as stop,
            patch.object(compare, "verify_content"),
            patch.object(runner, "memory_snapshot"),
            patch.object(runner.time, "sleep"),
            self.assertRaisesRegex(RuntimeError, "Lost focus"),
        ):
            runner.memory_visit("native", "1080x2424", cycles=12)
        self.assertEqual(shell.call_count, 2)
        stop.assert_called_once_with("native")

    def test_failed_trial_cleans_up_owned_packages_and_preserves_replacements(self):
        runner = compare_renderers
        labels = list(runner.BUILDS)
        packages = {key: {"app": app, "sha256": key} for key, (app, _) in runner.BUILDS.items()}
        installed = {}

        def adb(command, *args):
            if command == "install":
                installed[packages[args[-1]]["app"]] = args[-1]
            return "Success"

        def fail(apps):
            installed["control"] = "external replacement"
            raise RuntimeError("Test interruption")

        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(runner, "installed_hash", side_effect=installed.get),
            patch.object(runner, "environment"),
            patch.object(runner.device, "adb", side_effect=adb) as command,
            patch.object(compare, "metadata", side_effect=fail),
            patch("builtins.print"),
            self.assertRaisesRegex(RuntimeError, "Test interruption"),
        ):
            runner.run(dict(zip(labels, labels)), packages, Path(directory) / "run", 1)
        self.assertEqual([c for c in command.call_args_list if c.args[0] == "uninstall"],
                         [call("uninstall", runner.device.package("native"))])

    def test_benchmark_will_not_replace_an_unrecognized_installation(self):
        info = {"app": "native", "sha256": "after"}
        for owned in ({}, {"native": "before"}):
            with (
                patch.object(compare_renderers, "installed_hash", return_value="other"),
                patch.object(compare_renderers.device, "adb") as adb,
                self.assertRaises(RuntimeError),
            ):
                compare_renderers.install("test.apk", info, owned)
            adb.assert_not_called()

    def test_same_package_swaps_preserve_data_and_verify_the_new_binary(self):
        info = {"app": "native", "sha256": "after"}
        owned = {"native": "before"}
        with (
            patch.object(compare_renderers, "installed_hash", side_effect=["before", "after"]),
            patch.object(compare_renderers.device, "adb", return_value="Success") as adb,
        ):
            compare_renderers.install("test.apk", info, owned)
        adb.assert_called_once_with("install", "-r", "test.apk")
        self.assertEqual(owned, {"native": "after"})

    def test_first_buffers_keep_press_updates_and_ignore_unrelated_layers(self):
        pkg = APPS["native"].split("/")[0]
        events = [dict(pid=1, tid=1, ph="M", name="process_name", args={"name": pkg})]

        def event(name, ts, duration=1):
            events.append(dict(pid=1, tid=1, ph="X", name=name, ts=ts, dur=duration))

        def move(ts):
            event(f"publishMotionEvent(inputChannel=1 {pkg}/android.app.NativeActivity, action=MOVE)", ts)

        matching = "onFrameAvailable - VRI[NativeActivity]#0"
        event(matching, 101)  # Outside a queueBuffer.
        event("queueBuffer", 103, 20)
        event("onFrameAvailable - VRI[OtherActivity]#0", 105)
        event(matching, 110)
        move(120)
        move(210)
        event("queueBuffer", 220, 20)
        event(matching, 225)
        move(310)
        times = [SimpleNamespace(ts=x * 1000) for x in (100, 150, 200, 250, 300, 350)]
        with TraceProcessor(trace=BytesIO(json.dumps({"traceEvents": events}).encode())) as tp:
            rows = first_buffers(tp, "native", times[:4])
            self.assertEqual([r["first_move_ms"] for r in rows], [0.020, 0.010])
            self.assertEqual([r["first_buffer_ms"] for r in rows], [0.010, 0.025])
            with self.assertRaisesRegex(RuntimeError, "drag 3"):
                first_buffers(tp, "native", times)

    def test_response_has_one_record_per_drag_and_uses_per_trial_medians(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "feed.csv").write_text(
                "round,order,app,gestures,first_frame_ms\n"
                "1,1,control,2,50\n2,1,control,2,20\n3,1,control,2,40\n"
            )
            detail = root / "response.csv"
            detail.write_text(
                "scenario,round,app,drag,first_move_ms,first_buffer_ms,"
                "first_presentation_ms,main_cpu_to_buffer_ms\n" +
                "".join(
                    f"feed,{i // 2 + 1},control,{i % 2 + 1},3,5,{delay},1\n"
                    for i, delay in enumerate([10, 90, 20, 20, 40, 40])
                )
            )
            with redirect_stdout(StringIO()) as report:
                response_detail(root, "feed", ["control"], 3)
            self.assertIn("First display presentation | 40.0", report.getvalue())
            samples = detail.read_text()
            detail.write_text(samples.replace(",90,1", ",93,1"))
            with self.assertRaisesRegex(ValueError, "does not match"):
                response_detail(root, "feed", ["control"], 3)
            detail.write_text(samples.replace("control,2,", "control,1,"))
            with self.assertRaisesRegex(ValueError, "every drag once"):
                response_detail(root, "feed", ["control"], 3)

    def test_main_cpu_deducts_all_initial_windows_and_accounts_for_rounding(self):
        visit = {"frames": "100", "active_ms": "1700"}
        drags = [
            {"first_buffer_ms": "30", "main_cpu_to_buffer_ms": "10"},
            {"first_buffer_ms": "70", "main_cpu_to_buffer_ms": "30"},
        ]
        # (200 - 40) ms of CPU in (1700 - 100) ms of dragging.
        self.assertEqual(main_cpu_after_buffer(visit, drags, 2), 100)
        self.assertEqual(main_cpu_after_buffer(visit, drags, 0.3999), 0)
        for invalid in (0.2, 17, float("nan")):
            with self.assertRaisesRegex(ValueError, "Inconsistent main CPU"):
                main_cpu_after_buffer(visit, drags, invalid)
        with self.assertRaisesRegex(ValueError, "Inconsistent main CPU"):
            main_cpu_after_buffer(dict(visit, active_ms="100"), drags, 2)

    def test_response_joins_main_cpu_by_app_and_round(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "feed.csv").write_text(
                "round,order,app,gestures,first_frame_ms,frames,active_ms\n" +
                "".join(f"{i},{j},{app},1,60,50,850\n" for i in (1, 2, 3)
                        for j, app in enumerate(("control", "compact"), 1))
            )
            (root / "response.csv").write_text(
                "scenario,round,app,drag,first_move_ms,first_buffer_ms,"
                "first_presentation_ms,main_cpu_to_buffer_ms\n" +
                "".join(f"feed,{i},{app},1,4,50,60,{cpu}\n" for i in (3, 1, 2)
                        for app, cpu in (("compact", 20), ("control", 10)))
            )
            threads = root / "threads.csv"
            threads.write_text(
                "scenario,round,app,main_cpu_ms_per_frame\n" +
                "".join(f"feed,{i},{app},{cpu}\n" for i in (2, 3, 1)
                        for app, cpu in (("compact", 3.6), ("control", 1.8)))
            )
            with redirect_stdout(StringIO()) as report:
                response_detail(root, "feed", ["control", "compact"], 3)
            self.assertIn("Remaining CPU (ms/s) | 100.0 | 200.0", report.getvalue())
            self.assertIn("Until first buffer (ms) | +10.0 [+10.0, +10.0]", report.getvalue())
            self.assertIn("Remaining CPU (ms/s) | +100.0 [+100.0, +100.0]", report.getvalue())
            threads.write_text(threads.read_text().replace("feed,2,control", "feed,1,compact"))
            with self.assertRaisesRegex(ValueError, "duplicate thread"), redirect_stdout(StringIO()):
                response_detail(root, "feed", ["control", "compact"], 3)

    def test_native_renderers_use_the_activity_buffer_queue(self):
        events = []
        cases = ("direct", "worker", "renamed", "raster", "mixed", "hwui", "other", "both")
        for i, name in enumerate(cases):
            pid = 100 + 10 * i
            tid = pid if name == "direct" else pid + 1
            thread = {"worker": "SkikoRender", "hwui": "RenderThread"}.get(name, "Thread-11")
            events.extend([
                dict(pid=pid, tid=pid, ph="M", name="process_name", args={"name": name}),
                dict(pid=pid, tid=tid, ph="M", name="thread_name", args={"name": thread}),
            ])
            if name != "raster":
                events.append(dict(pid=pid, tid=tid, ph="X", name="eglSwapBuffers", ts=1, dur=30))
            if name in ("renamed", "mixed", "hwui", "both"):
                events.append(dict(pid=pid, tid=tid, ph="X", name="VRI[NativeActivity]#0", ts=3, dur=7))
            if name == "both":
                events.append(dict(pid=pid, tid=pid, ph="X", name="eglSwapBuffers", ts=40, dur=7))
            if name in ("raster", "mixed"):
                events.append(dict(pid=pid, tid=pid, ph="X", name="unlock", ts=45, dur=12))
        trace = BytesIO(json.dumps({"traceEvents": events}).encode())
        with TraceProcessor(trace=trace) as tp:
            self.assertEqual(native_renderer(tp, "direct"), "looper")
            self.assertEqual(native_renderer(tp, "worker"), "worker")
            self.assertEqual(native_renderer(tp, "renamed"), "worker")
            self.assertEqual(native_renderer(tp, "raster"), "raster")
            for excluded in ("mixed", "both", "hwui", "other", "missing"):
                self.assertIsNone(native_renderer(tp, excluded))

    def test_vulkan_requires_a_native_worker_queue_and_no_gl_or_raster_fallback(self):
        events = []
        cases = ("vulkan", "renamed", "egl", "hwui", "other", "main", "switched", "unlocked")
        for i, name in enumerate(cases):
            pid = 100 + 10 * i
            tid = pid if name == "main" else pid + 1
            thread = {"vulkan": "SkikoVulkan", "hwui": "RenderThread"}.get(name, "Thread-12")
            events.extend([
                dict(pid=pid, tid=pid, ph="M", name="process_name", args={"name": name}),
                dict(pid=pid, tid=tid, ph="M", name="thread_name", args={"name": thread}),
            ])
            if name == "egl":
                events.append(dict(pid=pid, tid=tid, ph="X", name="eglSwapBuffers", ts=1, dur=30))
            events.append(dict(pid=pid, tid=tid, ph="X", name="queueBuffer", ts=3, dur=20))
            window = "OtherActivity" if name == "other" else "NativeActivity"
            events.append(dict(pid=pid, tid=tid, ph="X", name=f"VRI[{window}]#0", ts=5, dur=8))
            if name == "switched":
                events.append(dict(pid=pid, tid=tid, ph="X", name="eglSwapBuffers", ts=40, dur=15))
                events.append(dict(pid=pid, tid=tid, ph="X", name="VRI[NativeActivity]#0", ts=42, dur=6))
            if name == "unlocked":
                events.append(dict(pid=pid, tid=pid, ph="X", name="unlock", ts=42, dur=6))
        with TraceProcessor(trace=BytesIO(json.dumps({"traceEvents": events}).encode())) as tp:
            self.assertEqual(native_renderer(tp, "vulkan"), "vulkan")
            self.assertEqual(native_renderer(tp, "renamed"), "vulkan")
            self.assertEqual(native_renderer(tp, "egl"), "worker")
            for name in ("hwui", "other", "main", "switched", "unlocked"):
                self.assertIsNone(native_renderer(tp, name), name)

    def test_vulkan_requires_driver_confirmation_from_the_current_process(self):
        with patch.object(compare_renderers.device, "shell") as shell:
            shell.side_effect = ["345", "Skiko: Vulkan frame presented"]
            compare_renderers.verify_vulkan("native")
            self.assertIn("--pid=345", shell.call_args[0][0])
            for values in ([""], ["1 2"], ["345", "empty"],
                           ["345", "Vulkan frame presented\nFalling back to raster"]):
                shell.side_effect = values
                with self.assertRaises(RuntimeError):
                    compare_renderers.verify_vulkan("native")

    def test_cache_drop_is_followed_by_new_preparation(self):
        with tempfile.TemporaryDirectory() as directory:
            args = SimpleNamespace(
                apps=["stock", "native"],
                scenarios=["cold", "onboarding"],
                startups=1,
                output=Path(directory) / "run",
            )
            with (
                patch.object(compare, "metadata", return_value={}),
                patch.object(compare, "prepare") as prepare,
                patch.object(compare, "startup", return_value={"displayed_ms": 200}),
                patch.object(compare, "stop"),
                patch("builtins.print"),
            ):
                compare.run(args)
            self.assertEqual(prepare.call_args_list, [call(args.apps, "onboarding")] * 2)
            read_trials(args.output / "onboarding.csv", args.apps, 1)

    def test_every_order_occurs_once_per_block(self):
        for apps in (list(APPS), ["stock", "control", "native"]):
            block = list(itertools.permutations(apps))
            n = len(block)
            schedule = list(orders(apps, 2 * n))
            self.assertEqual(schedule, list(orders(apps, 2 * n)))
            self.assertCountEqual(schedule[:n], block)
            self.assertCountEqual(schedule[n:], block)

    def test_short_four_app_runs_balance_position_and_preceding_app(self):
        for rounds in (4, 8):
            schedule = list(orders(list(APPS), rounds))
            self.assertEqual(len(set(schedule)), rounds)
            for i in range(0, rounds, 4):
                block = schedule[i : i + 4]
                for position in zip(*block):
                    self.assertCountEqual(position, APPS.keys())
                pairs = [pair for row in block for pair in itertools.pairwise(row)]
                self.assertCountEqual(pairs, itertools.permutations(APPS, 2))

    def test_warmup_drift_is_corrected_outside_capture(self):
        page = Mock()
        page.contains.side_effect = [False, True]
        with (
            patch.object(compare, "start"),
            patch.object(compare, "verify_content"),
            patch.object(compare, "wait_for", return_value=page) as wait,
            patch.object(compare, "shell") as shell,
            patch.object(compare.scroll, "capture") as capture,
            patch.object(compare.scroll, "analyze") as analyze,
            patch("builtins.print"),
        ):
            compare.scrolling("native", "interests", "check.pftrace", "1080x2424")
        self.assertEqual(page.contains.call_args_list, [call("Accessibility")] * 2)
        self.assertEqual(shell.call_count, 2)
        self.assertIn(" 300; sleep 1", shell.call_args.args[0])
        commands = [cmd for cmd in capture.call_args.args[1] if cmd.startswith("input")]
        self.assertEqual(len(commands), 6)
        self.assertTrue(all(cmd.endswith(" 850") for cmd in commands))
        wait.assert_called_with("native", "Interests", "Follow interest")
        analyze.assert_called_once_with("check.pftrace", "native", 6)

    def test_only_current_launch_is_measured(self):
        memory = "  TOTAL PSS:  40960    TOTAL RSS:  102400    TOTAL SWAP PSS: 0"
        logs = "\n".join(
            f"{time} I ActivityTaskManager: Fully drawn {APPS[app]}: +{duration}"
            for time, app, duration in (
                (99.5, "native", "200ms"),
                (100.1, "control", "321ms"),
                (100.2, "native", "1s34ms"),
            )
        )
        result = launch_metrics("native", 500, memory, logs, 100)
        self.assertEqual(
            result,
            {"displayed_ms": 500, "fully_drawn_ms": 1034, "pss_kib": 40960, "rss_kib": 102400},
        )
        with self.assertRaises(RuntimeError):
            launch_metrics("native", 500, memory, logs, 99)
        with self.assertRaises(RuntimeError):
            launch_metrics("native", 500, memory, logs, 101)
        with self.assertRaises(RuntimeError):
            launch_metrics("native", 500, "", logs, 100)

    def test_trials_are_paired_even_when_app_order_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            csv = Path(folder) / "cold.csv"
            csv.write_text("round,order,app\n1,1,native\n1,2,stock\n2,1,stock\n2,2,native\n")
            apps = ["stock", "native"]
            data = read_trials(csv, apps, 2)
            self.assertEqual([row["order"] for row in data["native"]], ["1", "2"])
            with self.assertRaises(ValueError):
                read_trials(csv, apps, 3)
            csv.write_text(csv.read_text().replace("2,2,native", "2,2,stock"))
            with self.assertRaises(ValueError):
                read_trials(csv, apps, 2)

    def test_median_of_paired_differences(self):
        self.assertEqual(paired([8, 1, 20], [10, 3, 22]), "-2.0 [-2.0, -2.0]")
        # The separate medians give 11 - 8 = 3. The paired deltas are 10, 2 and 2.
        self.assertTrue(paired([11, 10, 12], [1, 8, 10]).startswith("+2.0 "))
        self.assertEqual(percentile(list(range(20, 0, -1)), 0.95), 19)

    def test_short_scroll_check_reports_both_runs_without_intervals(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "feed.csv"
            path.write_text(
                "round,order,app,fps\n1,1,stock,12\n1,2,native,18\n2,1,native,16\n2,2,stock,13\n"
            )
            with redirect_stdout(output := StringIO()):
                table(path, {"fps": "Frames/s"}, ["stock", "native"], 2)
            self.assertIn("| Frames/s | 12.00 / 13.00 | 18.00 / 16.00 |", output.getvalue())
            self.assertNotIn("Native GL − Fork", output.getvalue())


if __name__ == "__main__":
    unittest.main()
