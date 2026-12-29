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
        self.write(json.dumps({"width": 10, "height": "big", "x": True, "y": -1200, "opacity": 7, "extra": 1}))
        s = overlay.load_settings(self.path)
        self.assertEqual(s["width"], 320)                         # raised to the minimum
        self.assertEqual(s["height"], overlay.DEFAULTS["height"])  # string ignored
        self.assertIsNone(s["x"])                                 # bool is not a coordinate
        self.assertEqual(s["y"], -1200)                           # negative is valid (left/upper monitor)
        self.assertEqual(s["opacity"], overlay.OPACITY_MAX)
        self.assertNotIn("extra", s)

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

    def test_free_port(self):
        port = overlay.free_port()
        self.assertTrue(0 < port < 65536)


if __name__ == "__main__":
    unittest.main()
