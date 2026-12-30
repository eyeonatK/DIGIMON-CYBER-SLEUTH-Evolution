"""Smoke tests that run app.py headlessly with Streamlit's AppTest."""
import os
import unittest

from streamlit.testing.v1 import AppTest

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


def run_app(lang="EN", overlay=None, blocked=None, pinned=None, guide=None):
    # Only the first run is used: AppTest fails re-running this app because it cannot
    # re-read selectboxes that use format_func ("'WarGreymon' is not in list").
    at = AppTest.from_file(APP, default_timeout=120)
    at.session_state.lang = lang
    if blocked is not None:
        at.session_state.blocked_list = list(blocked)
    if guide is not None:
        at.session_state.selected_digi_search = guide
    if pinned is not None:
        at.session_state.pinned_route = pinned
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

    def test_excluded_digimon_cannot_become_start_or_target(self):
        # NX Digimon are not in the route search; the guide must still show them, without set buttons
        at = run_app("EN", "1", guide="Omnimon NX")
        self.assertFalse(at.exception, at.exception)
        guide_box = [s for s in at.selectbox if s.key and s.key.startswith("digi_search_guide_sb_")][0]
        self.assertEqual(guide_box.value, "Omnimon NX")
        self.assertEqual(len(guide_box.options), 341)
        set_btns = [b for b in at.button if b.key and b.key.startswith("btn_set_")]
        self.assertEqual(len(set_btns), 2)
        self.assertTrue(all(b.disabled for b in set_btns))
        # a normal Digimon keeps them enabled
        at = run_app("EN", None, guide="Agumon")
        self.assertFalse(any(b.disabled for b in at.button if b.key and b.key.startswith("btn_set_")))

    def test_skill_attribute_filter_lists_only_skill_attributes(self):
        import digimon_core as core
        skills = core.load_all_data().skills_dict
        for lang in ("EN", "KO"):
            with self.subTest(lang=lang):
                at = run_app(lang)
                box = [s for s in at.selectbox if s.key == "sk_filter_attr"][0]
                opts = box.options[1:]  # first is "all"
                self.assertEqual(len(opts), len({sk['attr'] for sk in skills.values()}))
                self.assertNotIn("Vaccine" if lang == "EN" else "백신", opts)

    def pinned(self, start, target, done):
        import digimon_core as core
        d = core.load_all_data()
        _, path = core.find_optimal_path(d.graph, start, target, d.stage_map, d.req_map)
        steps = [list(p) for p in path[1:]]
        return {"id": 1, "rev": 0, "start": start, "target": target, "steps": steps,
                "done": done(len(steps))}

    def test_pinned_checklist(self):
        pr = self.pinned("Keramon", "Angewomon", lambda n: [True] + [False] * (n - 1))
        for overlay in (None, "1"):
            with self.subTest(overlay=overlay):
                at = run_app("EN", overlay, pinned=pr)
                self.assertFalse(at.exception, at.exception)
                checks = [c for c in at.checkbox if c.key and c.key.startswith("pin_chk_")]
                self.assertEqual(len(checks), len(pr["steps"]))
                self.assertEqual([c.value for c in checks], pr["done"])
                self.assertTrue(any("Next step: 02" in m.value for m in at.markdown))
                self.assertNotIn("pin_route_btn", [b.key for b in at.button])  # same route: no pin button
                self.assertFalse(any("differs" in c.value for c in at.caption))

    def test_pinned_route_after_ban_can_be_replaced(self):
        # Same start/target, but a ban changes the route: the old pin must be flagged and re-pinnable
        pr = self.pinned("Keramon", "Angewomon", lambda n: [False] * n)
        middle = pr["steps"][0][0]
        at = run_app("EN", "1", blocked=[middle], pinned=pr)
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(any("differs" in c.value for c in at.caption))
        self.assertIn("pin_route_btn", [b.key for b in at.button])

    def test_pinned_all_done_and_differs(self):
        pr = self.pinned("Agumon", "Greymon", lambda n: [True] * n)
        at = run_app("KO", "1", pinned=pr)
        self.assertFalse(at.exception, at.exception)
        self.assertTrue(at.success)                                    # target reached message
        self.assertTrue(any("다릅니다" in c.value for c in at.caption))  # differs from current start/target
        self.assertIn("pin_route_btn", [b.key for b in at.button])     # current route can be pinned


if __name__ == "__main__":
    unittest.main()
