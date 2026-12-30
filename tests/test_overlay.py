"""Tests for the parts of overlay.py that do not open a window."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import overlay  # noqa: E402


class TestSettings(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "s.json")

    def tearDown(self):
        self.dir.cleanup()

    def write(self, text):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_missing_file_gives_defaults(self):
        self.assertEqual(overlay.load_settings(self.path), overlay.DEFAULTS)

    def test_broken_or_wrong_type_file_gives_defaults(self):
        for text in ("", "{not json", "[]", "null", '"str"'):
            with self.subTest(text=text):
                self.write(text)
                self.assertEqual(overlay.load_settings(self.path), overlay.DEFAULTS)

    def test_bad_values_are_ignored_or_clamped(self):
        self.write(json.dumps({"width": 10, "height": "big", "x": 5, "y": -1200, "opacity": 7, "extra": 1}))
        s = overlay.load_settings(self.path)
        self.assertEqual(s["width"], 320)                         # raised to the minimum
        self.assertEqual(s["height"], overlay.DEFAULTS["height"])  # string ignored
        self.assertEqual((s["x"], s["y"]), (5, -1200))            # negative is valid (left/upper monitor)
        self.assertEqual(s["opacity"], overlay.OPACITY_MAX)
        self.assertNotIn("extra", s)

    def test_position_needs_both_x_and_y(self):
        for saved in ({"x": True, "y": -1200}, {"x": 100, "y": None}, {"x": 100}, {"y": 100},
                      {"x": 100, "y": "5"}, {"x": float("nan"), "y": 5}):
            with self.subTest(saved=saved):
                self.write(json.dumps(saved))
                s = overlay.load_settings(self.path)
                self.assertEqual((s["x"], s["y"]), (None, None))
                overlay.fit_to_screens(s, [(0, 0, 1280, 800)])  # must not raise

    def test_non_finite_and_huge_numbers_are_ignored(self):
        # json.dumps writes Infinity / NaN; json.load reads them (and 1e400) back as floats
        for text in ('{"width": Infinity, "height": -Infinity, "x": NaN, "y": 0, "opacity": NaN}',
                     '{"width": 1e400, "height": 1e300, "x": 1e9, "y": 1e9, "opacity": 1e400}'):
            with self.subTest(text=text):
                self.write(text)
                s = overlay.load_settings(self.path)
                self.assertEqual(s, overlay.DEFAULTS)

    def test_float_values_become_ints(self):
        self.write(json.dumps({"width": 500.7, "height": 700.2, "x": 10.5, "y": -3.9, "opacity": 0.55}))
        s = overlay.load_settings(self.path)
        self.assertEqual(s, {"width": 500, "height": 700, "x": 10, "y": -3, "opacity": 0.55})

    def test_round_trip(self):
        want = {"width": 500, "height": 700, "x": 10, "y": 20, "opacity": 0.6}
        overlay.save_settings(want, self.path)
        self.assertEqual(overlay.load_settings(self.path), want)

    def test_save_to_bad_path_does_not_raise(self):
        overlay.save_settings(overlay.DEFAULTS, os.path.join(self.dir.name, "no", "such", "dir", "s.json"))


class TestOpacity(unittest.TestCase):
    def test_clamp(self):
        cases = [(0.5, 0.5), (0, overlay.OPACITY_MIN), (-1, overlay.OPACITY_MIN), (2, 1.0),
                 ("0.8", 0.8), ("x", overlay.DEFAULTS["opacity"]), (None, overlay.DEFAULTS["opacity"]),
                 (0.92 + 0.1, 1.0), (0.3 - 0.1, overlay.OPACITY_MIN)]
        for val, want in cases:
            with self.subTest(val=val):
                self.assertEqual(overlay.clamp_opacity(val), want)


class TestHotkeys(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(overlay.parse_hotkey("ctrl+shift+d"), (0x0002 | 0x0004, ord("D")))
        self.assertEqual(overlay.parse_hotkey(" Ctrl + Alt + F9 "), (0x0002 | 0x0001, 0x78))
        self.assertEqual(overlay.parse_hotkey("shift+up"), (0x0004, 0x26))
        self.assertEqual(overlay.parse_hotkey("win+0"), (0x0008, 0x30))

    def test_invalid(self):
        for text in ("", "d", "ctrl", "ctrl+", "ctrl+shift", "ctrl+banana", "meta+d", "ctrl+ctrl+d", None, "ctrl+f13"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    overlay.parse_hotkey(text)

    def test_default_hotkeys_parse_and_differ(self):
        args = overlay.build_parser().parse_args([])
        keys = [overlay.parse_hotkey(getattr(args, f"hotkey_{n}"))
                for n in ("toggle", "more_opaque", "less_opaque", "click_through")]
        self.assertEqual(len(set(keys)), 4)


class TestFitToScreens(unittest.TestCase):
    MAIN = (0, 0, 1280, 800)       # e.g. 1920x1200 at 150% scaling, in pywebview's logical units
    LEFT = (-1920, 0, 1920, 1080)  # second monitor on the left (negative x)

    def fit(self, screens, **s):
        base = {"width": 440, "height": 860, "x": None, "y": None}
        base.update(s)
        return overlay.fit_to_screens(base, screens)

    def test_default_size_is_reduced_to_fit(self):
        self.assertEqual(self.fit([self.MAIN]), (None, None, 440, 800 - overlay.TASKBAR_ALLOWANCE))

    def test_saved_position_kept_and_pulled_inside(self):
        self.assertEqual(self.fit([self.MAIN], x=50, y=50, height=600), (50, 50, 440, 600))
        x, y, w, h = self.fit([self.MAIN], x=1200, y=700, height=600)
        self.assertEqual((w, h), (440, 600))
        self.assertLessEqual(x + w, 1280)
        self.assertLessEqual(y + h, 800 - overlay.TASKBAR_ALLOWANCE)

    def test_second_monitor_with_negative_coordinates(self):
        self.assertEqual(self.fit([self.MAIN, self.LEFT], x=-1000, y=100, height=700), (-1000, 100, 440, 700))

    def test_unplugged_monitor_position_is_dropped(self):
        self.assertEqual(self.fit([self.MAIN], x=-1000, y=100, height=600), (None, None, 440, 600))
        self.assertEqual(self.fit([self.MAIN], x=5000, y=5000, height=600)[:2], (None, None))

    def test_tiny_screen_and_no_screen_info(self):
        x, y, w, h = self.fit([(0, 0, 300, 250)], x=0, y=0)
        self.assertEqual((w, h), (300, 250))  # never larger than the screen
        self.assertEqual(self.fit([]), (None, None, 440, 860))
        self.assertEqual(self.fit([(0, 0, 0, 0)]), (None, None, 440, 860))

    def test_half_position_is_dropped(self):
        self.assertEqual(self.fit([self.MAIN], x=50, height=600), (None, None, 440, 600))
        self.assertEqual(self.fit([self.MAIN], y=50, height=600), (None, None, 440, 600))
        self.assertEqual(self.fit([], x=50), (None, None, 440, 860))


class TestUrls(unittest.TestCase):
    def test_split_url(self):
        cases = {
            "http://127.0.0.1:8501": ("http://127.0.0.1:8501", "http://127.0.0.1:8501/?overlay=1"),
            "http://127.0.0.1:8501/": ("http://127.0.0.1:8501", "http://127.0.0.1:8501/?overlay=1"),
            "http://h:1/app/?a=1": ("http://h:1/app", "http://h:1/app/?a=1&overlay=1"),
            "http://h:1/?overlay=0": ("http://h:1", "http://h:1/?overlay=1"),
        }
        for url, want in cases.items():
            with self.subTest(url=url):
                self.assertEqual(overlay.split_url(url), want)

    def test_split_url_rejects(self):
        for url in ("", "localhost:8501", "ftp://x", "http://", None):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    overlay.split_url(url)

    def test_bad_port_is_rejected_before_starting(self):
        for port in ("-1", "65536", "99999"):
            with self.subTest(port=port):
                with self.assertRaises(SystemExit) as cm:
                    overlay.main(["--port", port, "--no-hotkeys"])
                self.assertIn("--port", str(cm.exception.code))

    def test_free_port(self):
        port = overlay.free_port()
        self.assertTrue(0 < port < 65536)


if __name__ == "__main__":
    unittest.main()
