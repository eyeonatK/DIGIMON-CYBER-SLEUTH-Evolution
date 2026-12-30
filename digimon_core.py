"""Game data loading and route/skill logic, free of any Streamlit code.

app.py (the Streamlit UI) and the tests import from here, so the logic can be
checked without starting a server.
"""
import heapq
import json
import os
import re
from typing import NamedTuple

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STAGE_MIN_LEVELS = {
    'Baby': 1, 'In-Training': 5, 'Rookie': 9, 'Champion': 15,
    'Ultimate': 28, 'Mega': 50, 'Ultra': 65, 'Armor': 14
}

# Typos in "Skills by Digimon.xls" that do not match "Skills.xls"
SKILL_TYPO_MAP = {
    'commet hammer ii': 'comet hammer ii',
    'chronobreaker': 'chrono breaker'
}

# Korean search words -> English words used in skill names / descriptions
KO_SKILL_KEYWORDS = {
    "가속": "acceleration", "부스트": "boost", "리버설": "reversal", "반전": "reversal",
    "부활": "revival", "퍼펙트": "perfect", "오라": "aura", "차지": "charge",
    "필드": "field", "가디언": "guardian", "어택": "attack", "멘탈": "mental",
    "스피드": "speed", "디스펠": "dispel", "힐": "heal", "독": "poison",
    "베놈": "venom", "마비": "paraly", "수면": "sleep", "혼란": "panic",
    "스턴": "stun", "도트": "dot", "관통": "penetrat", "메테오": "meteor"
}


class GameData(NamedTuple):
    all_digimon_list: list
    stage_map: dict
    attr_map: dict
    req_map: dict
    graph: dict
    digimon_stats: dict
    digimon_skills: dict
    hm_mon_set: set
    nx_mon_set: set
    evo_from_map: dict
    evo_to_map: dict
    skills_dict: dict


def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def safe_int(val):
    if val is None or pd.isna(val): return 0
    val_str = str(val).replace('%', '').strip()
    try: return int(float(val_str))
    except ValueError: return 0


def portrait_slug(name):
    """File/URL slug of a Digimon portrait, e.g. 'Agumon (Blk)' -> 'agumon-black'."""
    slug = name.lower()
    slug = re.sub(r'\(blk\)', 'black', slug)
    slug = re.sub(r'\(blue\)', 'blue', slug)
    return re.sub(r'[^a-z0-9]+', '-', slug).strip('-')


# --- 스킬 분류기 (광역/단일, 카테고리 태깅) ---
def classify_skill(name, desc, sk_type, power):
    desc_low = str(desc).lower()
    name_low = str(name).lower()

    # 1. 공격 범위 (Scope)
    is_aoe = any(x in desc_low for x in ['all foes', 'all enem', 'all battle member', 'all allies', 'all party', 'all member', 'all dead', 'all ally'])
    scope = "AoE" if is_aoe else "Single"

    # 2. 효과 카테고리 (Categories)
    categories = []

    # Penetrating (관통)
    if 'penetrat' in desc_low:
        categories.append('Penetrating')

    # Status effects (상태이상)
    status_keywords = ['poison', 'paraly', 'sleep', 'panic', 'stun', 'bug', 'dot', 'death', 'confus', 'crystal', 'character reversal', 'reversal']
    if any(k in desc_low for k in status_keywords) or any(k in name_low for k in ['reversal', 'venom', 'poison', 'paraly', 'sleep', 'panic', 'stun', 'dot']):
        categories.append('Status')

    # Buffs (버프)
    buff_keywords = ['increase', 'boost', 'charge', 'double damage', 'raises', 'increase atk', 'increase def', 'increase int', 'increase spd', 'increase eva', 'increase crt', 'acceleration boost']
    if any(k in desc_low for k in buff_keywords) or any(k in name_low for k in ['charge', 'boost', 'aura', 'buff', 'acceleration']):
        categories.append('Buff')

    # Debuffs (디버프)
    debuff_keywords = ['reduce', 'lower', 'break', 'decrease', 'prevents', 'prevent stat', 'support end', 'dispel buff']
    if any(k in desc_low for k in debuff_keywords) or any(k in name_low for k in ['break', 'support end']):
        categories.append('Debuff')

    # Healing / Recovery / Revive / Dispel (회복/부활/해제)
    heal_keywords = ['restore', 'heal', 'reviv', 'recover', 'remove basic debuff', 'cure', 'dispel', 'aura', 'perfect revival', 'final aura', 'heal basic debuff']
    if any(k in desc_low for k in heal_keywords) or any(k in name_low for k in ['heal', 'aura', 'reviv', 'cure', 'dispel', 'restore']):
        categories.append('Heal')

    # Attack (공격)
    if power > 0 or 'attack' in desc_low or 'damage' in desc_low or sk_type in ['Physical', 'Magic']:
        categories.append('Attack')

    if not categories:
        categories.append('Support')

    return scope, categories


# --- 엑셀(세미콜론 CSV) 데이터 로딩 & 전방향/역방향 관계도 매핑 ---
def load_all_data(base_dir=BASE_DIR):
    df_evo = pd.read_csv(os.path.join(base_dir, 'Digivolutions.xls'), sep=';').dropna(subset=['Digivolves from', 'Digivolves to'])
    df_digimon = pd.read_csv(os.path.join(base_dir, 'Digimon.xls'), sep=';')
    df_req = pd.read_csv(os.path.join(base_dir, 'Digivolution Requirements.xls'), sep=';')
    df_skills = pd.read_csv(os.path.join(base_dir, 'Skills.xls'), sep=';')
    df_sbd = pd.read_csv(os.path.join(base_dir, 'Skills by Digimon.xls'), sep=';')

    # 빈 칸(NaN)이 화면에 'nan'으로 나오지 않게 채움 (예: Shoutmon, OmniShoutmon은 Stage가 비어 있음)
    df_digimon = df_digimon.fillna({'Stage': 'Unknown', 'Attribute': 'Unknown', 'Type': 'Unknown'})

    stage_map = dict(zip(df_digimon['Digimon'], df_digimon['Stage']))
    attr_map = dict(zip(df_digimon['Digimon'], df_digimon['Attribute']))

    req_map = {}
    hm_mon_set = set()
    for _, row in df_req.iterrows():
        digimon_name = str(row['Digimon']).strip()
        cond = str(row.get('Extra Condition', '')).strip() if pd.notna(row.get('Extra Condition')) and str(row.get('Extra Condition')).strip() != 'nan' else None
        if cond and 'hacker' in cond.lower():
            hm_mon_set.add(digimon_name)

        req_map[digimon_name] = {
            'Level': safe_int(row.get('Level')),
            'HP': safe_int(row.get('HP')),
            'SP': safe_int(row.get('SP')),
            'ATK': safe_int(row.get('ATK')),
            'DEF': safe_int(row.get('DEF')),
            'INT': safe_int(row.get('INT')),
            'SPD': safe_int(row.get('SPD')),
            'ABI': safe_int(row.get('ABI')),
            'CAM': safe_int(row.get('CAM')),
            'Extra': cond
        }

    nx_mon_set = set()
    digimon_stats = {}
    for _, row in df_digimon.iterrows():
        mon = str(row['Digimon']).strip()
        if 'nx' in mon.lower():
            nx_mon_set.add(mon)

        digimon_stats[mon] = {
            'Number': safe_int(row.get('Number')),
            'Stage': str(row.get('Stage', '')).strip(),
            'Type': str(row.get('Type', '')).strip(),
            'Attribute': str(row.get('Attribute', '')).strip(),
            'Memory': safe_int(row.get('Memory')),
            'Equip Slots': safe_int(row.get('Equip Slots')),
            'lv1': {
                'HP': safe_int(row.get('HP lvl 1')), 'SP': safe_int(row.get('SP lvl 1')),
                'ATK': safe_int(row.get('ATK lvl 1')), 'DEF': safe_int(row.get('DEF lvl 1')),
                'INT': safe_int(row.get('INT lvl 1')), 'SPD': safe_int(row.get('SPD lvl 1'))
            },
            'lv50': {
                'HP': safe_int(row.get('HP lvl 50')), 'SP': safe_int(row.get('SP lvl 50')),
                'ATK': safe_int(row.get('ATK lvl 50')), 'DEF': safe_int(row.get('DEF lvl 50')),
                'INT': safe_int(row.get('INT lvl 50')), 'SPD': safe_int(row.get('SPD lvl 50'))
            },
            'lv99': {
                'HP': safe_int(row.get('HP lvl 99')), 'SP': safe_int(row.get('SP lvl 99')),
                'ATK': safe_int(row.get('ATK lvl 99')), 'DEF': safe_int(row.get('DEF lvl 99')),
                'INT': safe_int(row.get('INT lvl 99')), 'SPD': safe_int(row.get('SPD lvl 99'))
            }
        }

    # 스킬 사전 구축
    skills_dict = {}
    for _, row in df_skills.iterrows():
        s_raw = str(row['Skill']).strip()
        s_clean = s_raw.replace("'", "").replace('"', '').lower()
        desc = str(row.get('Description', '')).strip()
        sk_type = str(row.get('Type', '')).strip()
        power = safe_int(row.get('Power'))
        sp = safe_int(row.get('SP Cost'))
        attr = str(row.get('Attribute', '')).strip()
        inheritable = str(row.get('Inheritable', '')).strip().lower() == 'yes'

        scope, categories = classify_skill(s_raw, desc, sk_type, power)

        skills_dict[s_clean] = {
            'name': s_raw,
            'clean_name': s_clean,
            'sp': sp,
            'type': sk_type,
            'power': power,
            'attr': attr,
            'inheritable': inheritable,
            'desc': desc,
            'scope': scope,
            'categories': categories,
            'teachers': []
        }

    # 디지몬별 스킬 매핑 & 스킬별 습득 디지몬(teachers) 역방향 매핑
    digimon_skills = {}
    for _, row in df_sbd.iterrows():
        mon = str(row['Digimon']).strip()
        raw_sname = str(row['Skill']).strip().replace("'", "").replace('"', '').lower()
        clean_sname = SKILL_TYPO_MAP.get(raw_sname, raw_sname)

        sk_info = skills_dict.get(clean_sname, {
            'name': str(row['Skill']).strip(), 'clean_name': clean_sname, 'sp': 0, 'type': 'Unknown', 'power': 0,
            'attr': 'Neutral', 'inheritable': False, 'desc': '', 'scope': 'Single', 'categories': ['Support'], 'teachers': []
        })
        lv = safe_int(row.get('Level'))

        if mon not in digimon_skills:
            digimon_skills[mon] = {'signature': [], 'inheritable': []}
        if sk_info['inheritable']:
            digimon_skills[mon]['inheritable'].append((lv, sk_info))
        else:
            digimon_skills[mon]['signature'].append((lv, sk_info))

        # 스킬별 습득 디지몬 등록
        if clean_sname in skills_dict:
            skills_dict[clean_sname]['teachers'].append({
                'digimon': mon,
                'level': lv,
                'stage': stage_map.get(mon, 'Unknown'),
                'attr': attr_map.get(mon, 'Neutral'),
                'memory': digimon_stats.get(mon, {}).get('Memory', 0)
            })

    # 진화 그래프 및 계통도 (이전 진화 전 / 다음 진화 후)
    graph = {}
    evo_from_map = {}
    evo_to_map = {}
    digimon_set = set()

    for _, row in df_evo.iterrows():
        src = str(row['Digivolves from']).strip()
        dst = str(row['Digivolves to']).strip()
        digimon_set.update([src, dst])

        graph.setdefault(src, []).append((dst, 'Evolve'))
        graph.setdefault(dst, []).append((src, 'Devolve'))
        evo_from_map.setdefault(dst, []).append(src)
        evo_to_map.setdefault(src, []).append(dst)

    return GameData(sorted(digimon_set), stage_map, attr_map, req_map, graph, digimon_stats,
                    digimon_skills, hm_mon_set, nx_mon_set, evo_from_map, evo_to_map, skills_dict)


# --- 경로 탐색 ---
def get_evolution_level_cost(mon, stage_map, req_map):
    """Cost of evolving INTO mon: its required level, else the stage's minimum level."""
    req = req_map.get(mon, {})
    lv = req.get('Level', 0)
    if lv > 0:
        return lv
    stg = stage_map.get(mon, 'Rookie')
    return STAGE_MIN_LEVELS.get(stg, 10)


def find_optimal_path(graph, start, target, stage_map, req_map, blocked_total_set=None):
    """Dijkstra over evolve/devolve edges.

    Evolve edge cost = required level of the next Digimon; devolve edge cost = 1.
    Digimon in blocked_total_set are never passed through (the target itself is allowed).
    Returns (total_cost, [(digimon, 'Start'|'Evolve'|'Devolve', edge_cost), ...]) or (None, None).
    """
    blocked_total_set = blocked_total_set or set()
    pq = [(0, start, [(start, 'Start', 0)])]
    visited = {}
    while pq:
        cost, curr, path = heapq.heappop(pq)
        if curr in visited and visited[curr] <= cost: continue
        visited[curr] = cost
        if curr == target: return cost, path
        for nxt, move_type in graph.get(curr, []):
            if nxt in blocked_total_set and nxt != target: continue
            edge_cost = 1 if move_type == 'Devolve' else get_evolution_level_cost(nxt, stage_map, req_map)
            new_cost = cost + edge_cost
            if nxt not in visited or new_cost < visited[nxt]:
                heapq.heappush(pq, (new_cost, nxt, path + [(nxt, move_type, edge_cost)]))
    return None, None


def evolution_requirements(mon, req_map):
    """Requirements to evolve into mon, as an ordered list of (key, value-string)."""
    req = req_map.get(mon, {})
    items = [(k, str(req[k])) for k in ['Level', 'HP', 'SP', 'ATK', 'DEF', 'INT', 'SPD', 'ABI'] if req.get(k, 0) > 0]
    if req.get('CAM', 0) > 0:
        items.append(('CAM', f"{req['CAM']}%"))
    if req.get('Extra'):
        items.append(('REQ', req['Extra']))
    return items


def format_requirements(items):
    """[('Level', '30'), ('ATK', '120'), ('REQ', 'x')] -> 'LV 30 · ATK 120 · x'."""
    out = []
    for k, v in items:
        if k == 'REQ':
            out.append(v)
        else:
            out.append(f"{'LV' if k == 'Level' else k} {v}")
    return " · ".join(out)


def next_open_step(done):
    """Index of the first unchecked step in done (list of bools), or None if all are checked."""
    for i, d in enumerate(done):
        if not d:
            return i
    return None


def route_matches(steps, path):
    """True if pinned steps ([mon, move, cost], start excluded) are the same moves as path
    (find_optimal_path result, start included). Costs are not compared."""
    if not path:
        return False
    return [tuple(s[:2]) for s in steps] == [tuple(p[:2]) for p in path[1:]]


# --- 스킬 검색 ---
def expand_ko_query(query):
    """Replace Korean keywords in a lower-cased query with their English words."""
    for ko_k, en_v in KO_SKILL_KEYWORDS.items():
        if ko_k in query:
            query = query.replace(ko_k, en_v)
    return query


def filter_skills(skills_dict, query="", inheritable="inheritable", scope=None, attr=None, category=None):
    """Filter skills.

    query: free text (lower-cased here); Korean keywords are expanded.
    inheritable: 'inheritable' (only), 'all', or 'signature' (only non-inheritable).
    scope: None, 'AoE' or 'Single'. attr: None or a raw attribute ('Fire', ...).
    category: None or a raw category ('Attack', 'Penetrating', 'Buff', 'Debuff', 'Status', 'Heal').
    Result is sorted: inheritable first, then by name.
    """
    query = (query or "").strip().lower()
    query_alias = expand_ko_query(query)
    result = []
    for clean_name, s in skills_dict.items():
        if query:
            match_name = query in s['name'].lower() or query_alias in clean_name
            match_desc = query in s['desc'].lower() or query_alias in s['desc'].lower()
            if not match_name and not match_desc:
                continue
        if inheritable == "inheritable" and not s['inheritable']:
            continue
        if inheritable == "signature" and s['inheritable']:
            continue
        if scope and s['scope'] != scope:
            continue
        if attr and s['attr'] != attr:
            continue
        if category and category not in s['categories']:
            continue
        result.append(s)
    result.sort(key=lambda x: (not x['inheritable'], x['name']))
    return result
