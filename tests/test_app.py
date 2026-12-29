"""Smoke tests that run app.py headlessly with Streamlit's AppTest."""
import os
import unittest

from streamlit.testing.v1 import AppTest

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


def run_app(lang="EN", overlay=None, blocked=None):
    # Only the first run is used: AppTest fails re-running this app because it cannot
    # re-read selectboxes that use format_func ("'WarGreymon' is not in list").
    at = AppTest.from_file(APP, default_timeout=120)
    at.session_state.lang = lang
    if blocked is not None:
        at.session_state.blocked_list = list(blocked)
    if overlay is not None:
        at.query_params["overlay"] = overlay
    at.run()
    return at


class TestAppRuns(unittest.TestCase):
    def test_modes_and_languages(self):
        for overlay in (None, "1", "0", "", "garbage"):
            for lang in ("EN", "KO"):
                with self.subTest(overlay=overlay, lang=lang):
                    at = run_app(lang, overlay)
                    self.assertFalse(at.exception, at.exception)
                    self.assertEqual(len(at.tabs), 3)
                    self.assertFalse(at.error)  # default route Keramon -> Angewomon exists

    def test_overlay_uses_settings_panel_instead_of_sidebar(self):
        normal = run_app("EN")
        self.assertTrue(len(normal.sidebar.radio) == 1)
        ov = run_app("EN", "1")
        self.assertEqual(len(ov.sidebar.radio), 0)
        self.assertEqual(len(ov.radio), 1)          # language radio now lives in the ⚙ expander
        self.assertEqual(ov.tabs[0].label, "🔀 Route")

    def test_ban_reroutes(self):
        ban_names = lambda at: [b.key[len("ban_"):].rsplit("_", 1)[0] for b in at.button
                                if b.key and b.key.startswith("ban_")]
        first = ban_names(run_app("EN", "1"))
        self.assertTrue(first)
        at = run_app("EN", "1", blocked=[first[0]])
        self.assertFalse(at.exception)
        self.assertNotIn(first[0], ban_names(at))
        self.assertEqual(len([b for b in at.button if b.key and b.key.startswith("unban_sb_")]), 1)


if __name__ == "__main__":
    unittest.main()
