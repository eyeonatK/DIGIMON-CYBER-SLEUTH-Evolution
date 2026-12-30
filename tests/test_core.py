"""Tests for digimon_core (run: python -m unittest discover -s tests)."""
import heapq
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import digimon_core as core  # noqa: E402

DATA = core.load_all_data()


def reference_cost(graph, start, target, stage_map, req_map, blocked):
    """Plain Dijkstra on costs only, written separately to cross-check find_optimal_path."""
    dist = {start: 0}
    pq = [(0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, math.inf):
            continue
        if u == target:
            return d
        for v, move in graph.get(u, []):
            if v in blocked and v != target:
                continue
            w = 1 if move == 'Devolve' else core.get_evolution_level_cost(v, stage_map, req_map)
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                heapq.heappush(pq, (d + w, v))
    return None


class TestDataLoading(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(DATA.digimon_stats), 341)       # rows in Digimon.xls
        self.assertEqual(len(DATA.all_digimon_list), 336)    # Digimon that appear in Digivolutions.xls
        self.assertEqual(len(DATA.nx_mon_set), 5)

    def test_no_nan_text_in_digimon_fields(self):
        for mon, st in DATA.digimon_stats.items():
            for field in ('Stage', 'Type', 'Attribute'):
                with self.subTest(mon=mon, field=field):
                    self.assertNotIn(st[field].lower(), ('nan', ''))
        for mon, stage in DATA.stage_map.items():
            self.assertIsInstance(stage, str, mon)
        self.assertEqual(DATA.stage_map['OmniShoutmon'], 'Unknown')
        for sk in DATA.skills_dict.values():
            for t in sk['teachers']:
                self.assertNotEqual(str(t['stage']).lower(), 'nan', t)

    def test_graph_is_symmetric(self):
        for src, edges in DATA.graph.items():
            for dst, move in edges:
                back = 'Devolve' if move == 'Evolve' else 'Evolve'
                self.assertIn((src, back), DATA.graph[dst])

    def test_typo_skills_are_linked(self):
        for fixed in core.SKILL_TYPO_MAP.values():
            self.assertIn(fixed, DATA.skills_dict)
            self.assertTrue(DATA.skills_dict[fixed]['teachers'])


class TestHelpers(unittest.TestCase):
    def test_safe_int(self):
        cases = [(None, 0), (float('nan'), 0), ('', 0), ('abc', 0), ('12%', 12),
                 (' 7 ', 7), ('3.9', 3), (0, 0), (-5, -5), (99.0, 99)]
        for val, want in cases:
            with self.subTest(val=val):
                self.assertEqual(core.safe_int(val), want)

    def test_portrait_slug(self):
        cases = [('Agumon', 'agumon'), ('Agumon (Blk)', 'agumon-black'),
                 ('Gabumon (Blue)', 'gabumon-blue'), ('Omnimon Zwart D', 'omnimon-zwart-d'),
                 ('  Mega--Man!! ', 'mega-man'), ('', '')]
        for name, want in cases:
            with self.subTest(name=name):
                self.assertEqual(core.portrait_slug(name), want)

    def test_classify_skill(self):
        self.assertEqual(core.classify_skill('X', 'Deal damage to all foes', 'Magic', 100),
                         ('AoE', ['Attack']))
        self.assertEqual(core.classify_skill('Nothing', '', '', 0), ('Single', ['Support']))
        _, cats = core.classify_skill('Acceleration Boost', 'Increase SPD of all allies', 'Support', 0)
        self.assertIn('Buff', cats)

    def test_evolution_requirements(self):
        req_map = {'A': {'Level': 30, 'HP': 0, 'ATK': 120, 'CAM': 50, 'Extra': 'Hacker\'s Memory'},
                   'B': {}}
        self.assertEqual(core.evolution_requirements('A', req_map),
                         [('Level', '30'), ('ATK', '120'), ('CAM', '50%'), ('REQ', "Hacker's Memory")])
        self.assertEqual(core.evolution_requirements('B', req_map), [])
        self.assertEqual(core.evolution_requirements('missing', req_map), [])


class TestChecklistHelpers(unittest.TestCase):
    def test_format_requirements(self):
        self.assertEqual(core.format_requirements([]), "")
        self.assertEqual(core.format_requirements([('Level', '30'), ('ATK', '120'), ('CAM', '50%'), ('REQ', 'Item: X')]),
                         "LV 30 · ATK 120 · CAM 50% · Item: X")

    def test_next_open_step(self):
        self.assertEqual(core.next_open_step([]), None)
        self.assertEqual(core.next_open_step([True, True]), None)
        self.assertEqual(core.next_open_step([False, True]), 0)
        self.assertEqual(core.next_open_step([True, False, False]), 1)
        self.assertEqual(core.next_open_step([True, False, True]), 1)  # an unchecked step in the middle counts

    def test_route_matches(self):
        path = [("A", "Start", 0), ("B", "Evolve", 20), ("C", "Devolve", 1)]
        steps = [["B", "Evolve", 20], ["C", "Devolve", 1]]
        self.assertTrue(core.route_matches(steps, path))
        self.assertTrue(core.route_matches([["B", "Evolve", 99], ["C", "Devolve", 1]], path))  # cost ignored
        self.assertFalse(core.route_matches([["B", "Evolve", 20]], path))                       # shorter
        self.assertFalse(core.route_matches([["X", "Evolve", 20], ["C", "Devolve", 1]], path))  # other Digimon
        self.assertFalse(core.route_matches([["B", "Devolve", 20], ["C", "Devolve", 1]], path))  # other move
        self.assertFalse(core.route_matches(steps, None))                                       # no route now
        self.assertFalse(core.route_matches(steps, []))
        self.assertTrue(core.route_matches([], [("A", "Start", 0)]))


class TestFindOptimalPath(unittest.TestCase):
    def path(self, s, t, blocked=None):
        return core.find_optimal_path(DATA.graph, s, t, DATA.stage_map, DATA.req_map, blocked)

    def test_same_start_and_target(self):
        self.assertEqual(self.path('Agumon', 'Agumon'), (0, [('Agumon', 'Start', 0)]))

    def test_unknown_digimon(self):
        self.assertEqual(self.path('NoSuchMon', 'Agumon'), (None, None))
        self.assertEqual(self.path('Agumon', 'NoSuchMon'), (None, None))
        self.assertEqual(self.path('', 'Agumon'), (None, None))

    def test_default_example(self):
        cost, path = self.path('Keramon', 'Angewomon')
        self.assertIsNotNone(cost)
        self.assertEqual(path[0], ('Keramon', 'Start', 0))
        self.assertEqual(path[-1][0], 'Angewomon')

    def test_random_paths_are_valid_and_optimal(self):
        rng = random.Random(7)
        mons = DATA.all_digimon_list
        for _ in range(300):
            s, t = rng.sample(mons, 2)
            blocked = set(rng.sample(mons, 4))
            with self.subTest(start=s, target=t):
                cost, path = self.path(s, t, blocked)
                self.assertEqual(cost, reference_cost(DATA.graph, s, t, DATA.stage_map, DATA.req_map, blocked))
                if path is None:
                    continue
                self.assertEqual(path[0], (s, 'Start', 0))
                self.assertEqual(path[-1][0], t)
                self.assertEqual(sum(c for _, _, c in path), cost)
                for (a, _, _), (b, move, _) in zip(path, path[1:]):
                    self.assertIn((b, move), DATA.graph[a])
                for mon, _, _ in path[1:-1]:
                    self.assertNotIn(mon, blocked)

    def test_blocked_target_is_still_reachable(self):
        cost_free, _ = self.path('Keramon', 'Angewomon')
        cost_blk, path = self.path('Keramon', 'Angewomon', {'Angewomon'})
        self.assertEqual(cost_free, cost_blk)
        self.assertEqual(path[-1][0], 'Angewomon')

    def test_blocking_every_neighbor_cuts_the_route(self):
        neighbors = {n for n, _ in DATA.graph['Keramon']}
        self.assertEqual(self.path('Keramon', 'Angewomon', neighbors - {'Angewomon'}), (None, None))


class TestFilterSkills(unittest.TestCase):
    sk = DATA.skills_dict

    def names(self, **kw):
        return [s['clean_name'] for s in core.filter_skills(self.sk, **kw)]

    def test_inheritable_modes(self):
        inh = core.filter_skills(self.sk, inheritable='inheritable')
        sig = core.filter_skills(self.sk, inheritable='signature')
        every = core.filter_skills(self.sk, inheritable='all')
        self.assertTrue(all(s['inheritable'] for s in inh))
        self.assertTrue(not any(s['inheritable'] for s in sig))
        self.assertEqual(len(every), len(self.sk))
        self.assertEqual(len(inh) + len(sig), len(every))

    def test_sorted_inheritable_first_then_name(self):
        res = core.filter_skills(self.sk, inheritable='all')
        keys = [(not s['inheritable'], s['name']) for s in res]
        self.assertEqual(keys, sorted(keys))

    def test_query_normalization_and_korean(self):
        base = self.names(query='acceleration boost')
        self.assertIn('acceleration boost', base)
        self.assertEqual(self.names(query='  ACCELERATION Boost '), base)
        self.assertIn('acceleration boost', self.names(query='가속'))
        self.assertEqual(self.names(query='zzzz-no-skill'), [])
        self.assertEqual(self.names(query=''), self.names(query=None))

    def test_scope_attr_category(self):
        for s in core.filter_skills(self.sk, inheritable='all', scope='AoE'):
            self.assertEqual(s['scope'], 'AoE')
        fire = core.filter_skills(self.sk, inheritable='all', attr='Fire')
        self.assertTrue(fire)
        self.assertTrue(all(s['attr'] == 'Fire' for s in fire))
        self.assertEqual(core.filter_skills(self.sk, inheritable='all', attr='NoSuchAttr'), [])
        for s in core.filter_skills(self.sk, inheritable='all', category='Penetrating'):
            self.assertIn('Penetrating', s['categories'])


if __name__ == '__main__':
    unittest.main()
