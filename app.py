import streamlit as st
import os
import base64

import digimon_core as core
from digimon_core import BASE_DIR, find_optimal_path, portrait_slug, filter_skills, load_json

# --- 1. 기본 페이지 설정 ---
# ?overlay=1 : 게임 위에 띄우는 좁은 창용 화면 (overlay.py가 이 주소로 엽니다)
OVERLAY = str(st.query_params.get("overlay", "")).strip().lower() in ("1", "true", "yes", "on")

st.set_page_config(
    page_title="DIGIMON STORY: CYBER SLEUTH // EVOLUTION & FIELD GUIDE",
    page_icon="⚡",
    layout="centered" if OVERLAY else "wide",
    initial_sidebar_state="collapsed" if OVERLAY else "expanded"
)

# --- 2. 다국어 사전 파일 로드 (locales.json & digimon_names_ko.json) ---
KO_NAME_DICT = load_json(os.path.join(BASE_DIR, "digimon_names_ko.json"), {})
LOCALE_TEXT = load_json(os.path.join(BASE_DIR, "locales.json"), {
    "KO": {"sys_title": "DIGIMON STORY: CYBER SLEUTH", "sys_sub": "최적 진화/퇴화 경로 & 디지몬 도감 및 스킬 계승 탐색기"},
    "EN": {"sys_title": "DIGIMON STORY: CYBER SLEUTH", "sys_sub": "Evolution Route Solver, Field Guide & Skill Inheritance"}
})

# --- 3. UI/CSS 디자인 시스템 ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;600;700;800;900&family=Space+Grotesk:wght@400;500;600;700&family=Pretendard:wght@400;500;600;700;800&display=swap');

    /* 기본 레이아웃 & 사이버 배경 그리드 */
    html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #030712 !important;
        color: #f1f5f9 !important;
    }

    .stApp {
        background-color: #030712 !important;
        background-image: 
            linear-gradient(rgba(56, 189, 248, 0.03) 1px, transparent 1px),
            linear-gradient(90deg, rgba(56, 189, 248, 0.03) 1px, transparent 1px),
            radial-gradient(circle at 50% 0%, rgba(30, 58, 138, 0.18) 0%, transparent 70%);
        background-size: 32px 32px, 32px 32px, 100% 100%;
        color: #f1f5f9 !important;
        font-family: 'Pretendard', -apple-system, sans-serif;
    }

    /* 전역 텍스트 색상 강제 (OS/브라우저 라이트 모드 방어) */
    [data-testid="stMarkdownContainer"], 
    [data-testid="stMarkdownContainer"] p, 
    [data-testid="stMarkdownContainer"] span, 
    [data-testid="stMarkdownContainer"] div,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] h4,
    [data-testid="stMarkdownContainer"] h5,
    [data-testid="stMarkdownContainer"] h6,
    [data-testid="stMarkdownContainer"] strong {
        color: #f1f5f9 !important;
    }

    /* 인풋 & 드롭다운 팝업 전역 색상 강제 */
    input, textarea, 
    div[data-baseweb="input"] input,
    div[data-baseweb="select"] input,
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] div {
        color: #f1f5f9 !important;
    }

    div[data-baseweb="popover"],
    div[data-baseweb="menu"],
    ul[role="listbox"],
    li[role="option"] {
        background-color: #090e1c !important;
        color: #f1f5f9 !important;
    }
    li[role="option"]:hover,
    li[role="option"][aria-selected="true"] {
        background-color: #1e293b !important;
        color: #38bdf8 !important;
    }

    /* 라디오 버튼 & 체크박스 텍스트 */
    div[data-testid="stRadio"] label,
    div[data-testid="stRadio"] label p,
    div[data-testid="stRadio"] label span,
    div[data-testid="stCheckbox"] label,
    div[data-testid="stCheckbox"] label p,
    div[data-testid="stCheckbox"] label span {
        color: #cbd5e1 !important;
    }

    [data-testid="stExpander"] details summary,
    [data-testid="stExpander"] details summary p,
    [data-testid="stExpander"] details summary span {
        color: #e2e8f0 !important;
    }

    /* 상단 헤더 & 메뉴 설정 */
    header[data-testid="stHeader"] {
        background: transparent !important;
        z-index: 100 !important;
    }
    #MainMenu, [data-testid="stToolbarActions"], [data-testid="stDecoration"], footer {
        display: none !important;
    }

    /* 사이드바 열기/닫기 토글 버튼 */
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="stSidebarCollapseButton"],
    [data-testid="stExpandSidebarButton"] {
        display: inline-flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        color: #38bdf8 !important;
        background-color: #090e1a !important;
        border: 1px solid rgba(56, 189, 248, 0.4) !important;
        border-radius: 8px !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.5) !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        z-index: 999999 !important;
    }
    [data-testid="stSidebarCollapsedControl"] svg,
    [data-testid="stSidebarCollapseButton"] svg,
    [data-testid="stExpandSidebarButton"] svg {
        fill: #38bdf8 !important;
        color: #38bdf8 !important;
    }
    [data-testid="stSidebarCollapsedControl"]:hover,
    [data-testid="stSidebarCollapseButton"]:hover,
    [data-testid="stExpandSidebarButton"]:hover {
        background-color: #111c33 !important;
        border-color: #38bdf8 !important;
        box-shadow: 0 0 16px rgba(56, 189, 248, 0.6) !important;
    }

    /* 사이드바 */
    [data-testid="stSidebar"] {
        background: #060a14 !important;
        border-right: 1px solid rgba(56, 189, 248, 0.12) !important;
        box-shadow: 4px 0 24px rgba(0, 0, 0, 0.5) !important;
    }

    .main .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 4rem !important;
        max-width: 1080px;
    }

    /* 사이버 HUD 헤더 배너 */
    .cyber-banner {
        position: relative;
        background: rgba(10, 16, 30, 0.8);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(56, 189, 248, 0.22);
        border-radius: 12px;
        padding: 18px 24px;
        margin-bottom: 14px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.45);
        overflow: hidden;
    }
    .cyber-banner::before {
        content: '';
        position: absolute;
        top: 0; left: 0; width: 4px; height: 100%;
        background: linear-gradient(180deg, #38bdf8, #818cf8);
    }
    .cyber-title {
        font-family: 'Orbitron', monospace;
        font-weight: 800;
        font-size: 1.45rem;
        letter-spacing: 2px;
        background: linear-gradient(90deg, #38bdf8 0%, #cbd5e1 60%, #94a3b8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        line-height: 1.2;
    }
    .cyber-sub {
        color: #94a3b8;
        font-size: 0.82rem;
        margin-top: 5px;
        font-family: 'Space Grotesk', 'Pretendard', sans-serif;
        letter-spacing: 0.5px;
    }

    /* 상단 네비게이션 탭 바 스타일링 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(9, 14, 28, 0.7);
        border: 1px solid rgba(56, 189, 248, 0.2);
        border-radius: 10px;
        padding: 5px;
        margin-bottom: 20px;
    }
    .stTabs [data-baseweb="tab"] {
        font-family: 'Orbitron', 'Pretendard', monospace !important;
        font-size: 0.84rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.5px;
        color: #94a3b8 !important;
        border-radius: 7px !important;
        padding: 8px 18px !important;
        transition: all 0.2s ease !important;
        border: 1px solid transparent !important;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.2) 0%, rgba(30, 58, 138, 0.4) 100%) !important;
        color: #38bdf8 !important;
        border: 1px solid rgba(56, 189, 248, 0.45) !important;
        box-shadow: 0 0 14px rgba(56, 189, 248, 0.25) !important;
    }

    /* 툴바 그리드 컬럼 수평 정렬 */
    div[data-testid="column"] {
        display: flex !important;
        flex-direction: column !important;
        justify-content: flex-start !important;
    }

    /* 선택창 및 인풋 라벨 정렬 */
    div[data-testid="stSelectbox"] label,
    div[data-testid="stTextInput"] label {
        min-height: 22px !important;
        max-height: 22px !important;
        display: flex !important;
        align-items: center !important;
        margin-bottom: 4px !important;
        overflow: hidden !important;
    }

    div[data-testid="stSelectbox"] label p,
    div[data-testid="stTextInput"] label p {
        font-family: 'Space Grotesk', 'Pretendard', sans-serif !important;
        font-size: 0.73rem !important;
        color: #38bdf8 !important;
        letter-spacing: 0.3px !important;
        font-weight: 700 !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
        margin: 0 !important;
        line-height: 1.2 !important;
    }

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div {
        background-color: #070c18 !important;
        border: 1px solid rgba(56, 189, 248, 0.25) !important;
        border-radius: 8px !important;
        color: #f1f5f9 !important;
        font-weight: 600 !important;
        min-height: 38px !important;
    }
    div[data-baseweb="select"] > div:hover,
    div[data-baseweb="input"] > div:hover {
        border-color: #38bdf8 !important;
    }

    /* Swap 버튼 */
    .swap-btn-wrap button {
        height: 40px !important;
        margin-top: 26px !important;
        background-color: #0b1324 !important;
        border: 1px solid rgba(56, 189, 248, 0.4) !important;
        font-size: 1.1rem !important;
        font-weight: 700 !important;
    }

    /* 텔레메트리 대시보드 (요약 바) */
    .telemetry-board {
        background: rgba(8, 14, 26, 0.85);
        border: 1px solid rgba(56, 189, 248, 0.2);
        border-radius: 10px;
        padding: 12px 18px;
        margin: 14px 0 20px 0;
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
        gap: 16px;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
    }
    .tele-item {
        border-left: 2px solid rgba(56, 189, 248, 0.3);
        padding-left: 12px;
    }
    .tele-title {
        font-family: 'Orbitron', monospace;
        font-size: 0.68rem;
        color: #64748b;
        letter-spacing: 1px;
    }
    .tele-val {
        font-family: 'Orbitron', monospace;
        font-size: 1.25rem;
        font-weight: 800;
        color: #38bdf8;
        margin-top: 2px;
    }
    .tele-sub {
        font-size: 0.75rem;
        color: #94a3b8;
        margin-top: 2px;
    }

    /* 타임라인 노드 카드 */
    .node-card {
        background: rgba(11, 18, 33, 0.75);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(56, 189, 248, 0.15);
        border-radius: 10px;
        padding: 12px 16px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
        display: flex;
        align-items: center;
        gap: 14px;
        position: relative;
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .node-card:hover {
        border-color: rgba(56, 189, 248, 0.4);
        background: rgba(15, 23, 42, 0.85);
    }
    .node-start {
        border-left: 4px solid #38bdf8 !important;
        background: linear-gradient(90deg, rgba(56, 189, 248, 0.07) 0%, rgba(11, 18, 33, 0.75) 100%);
    }
    .node-evo {
        border-left: 4px solid #10b981 !important;
        background: linear-gradient(90deg, rgba(16, 185, 129, 0.06) 0%, rgba(11, 18, 33, 0.75) 100%);
    }
    .node-dev {
        border-left: 4px solid #3b82f6 !important;
        background: linear-gradient(90deg, rgba(59, 130, 246, 0.06) 0%, rgba(11, 18, 33, 0.75) 100%);
    }

    /* 노드 인덱스 번호 */
    .node-idx {
        font-family: 'Orbitron', monospace;
        font-size: 0.85rem;
        font-weight: 800;
        color: #64748b;
        letter-spacing: 1px;
        width: 28px;
        text-align: center;
        flex-shrink: 0;
    }

    /* 썸네일 포트레이트 */
    .digi-thumb-wrap {
        position: relative;
        width: 52px;
        height: 52px;
        border-radius: 10px;
        background: #090e1c;
        border: 1px solid rgba(56, 189, 248, 0.25);
        padding: 2px;
        flex-shrink: 0;
    }
    .digi-thumb-img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        border-radius: 7px;
    }

    /* 디지몬 이름 및 태그 */
    .mon-name-main {
        font-size: 1.12rem;
        font-weight: 700;
        color: #ffffff;
        letter-spacing: -0.2px;
    }
    .mon-name-en {
        font-size: 0.8rem;
        color: #94a3b8;
        margin-left: 6px;
        font-weight: 500;
    }

    /* 정밀 스탯 칩 */
    .stat-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 5px;
        margin-top: 6px;
    }
    .stat-pill {
        display: inline-flex;
        align-items: center;
        background: #080d19;
        border: 1px solid #1e293b;
        border-radius: 4px;
        padding: 2px 7px;
        font-family: 'Orbitron', monospace;
        font-size: 0.7rem;
        font-weight: 600;
        color: #cbd5e1;
    }
    .stat-pill .stat-k {
        color: #64748b;
        margin-right: 4px;
        font-size: 0.65rem;
    }
    .stat-pill .stat-v {
        color: #38bdf8;
    }
    .stat-extra {
        background: rgba(244, 63, 94, 0.08);
        border-color: rgba(244, 63, 94, 0.3);
    }
    .stat-extra .stat-k { color: #f43f5e; }
    .stat-extra .stat-v { color: #fca5a5; font-family: 'Pretendard', sans-serif; }

    /* 세대 및 속성 뱃지 */
    .hud-badge {
        font-size: 0.68rem;
        font-weight: 700;
        padding: 2px 6px;
        border-radius: 4px;
        display: inline-block;
        letter-spacing: 0.3px;
    }
    .stg-baby { background: rgba(56, 189, 248, 0.15); color: #7dd3fc; border: 1px solid rgba(56, 189, 248, 0.3); }
    .stg-rookie { background: rgba(16, 185, 129, 0.15); color: #6ee7b7; border: 1px solid rgba(16, 185, 129, 0.3); }
    .stg-champion { background: rgba(59, 130, 246, 0.15); color: #93c5fd; border: 1px solid rgba(59, 130, 246, 0.3); }
    .stg-ultimate { background: rgba(168, 85, 247, 0.15); color: #d8b4fe; border: 1px solid rgba(168, 85, 247, 0.3); }
    .stg-mega { background: rgba(244, 63, 94, 0.15); color: #fda4af; border: 1px solid rgba(244, 63, 94, 0.3); }
    .stg-ultra { background: rgba(245, 158, 11, 0.18); color: #fcd34d; border: 1px solid rgba(245, 158, 11, 0.4); }
    .stg-unknown { background: #1e293b; color: #94a3b8; }

    .attr-vac { background: rgba(245, 158, 11, 0.12); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.25); }
    .attr-data { background: rgba(6, 182, 212, 0.12); color: #67e8f9; border: 1px solid rgba(6, 182, 212, 0.25); }
    .attr-vir { background: rgba(239, 68, 68, 0.12); color: #fca5a5; border: 1px solid rgba(239, 68, 68, 0.25); }
    .attr-free { background: rgba(148, 163, 184, 0.12); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.25); }

    /* 타임라인 연결선 */
    .circuit-link {
        display: flex;
        flex-direction: column;
        align-items: center;
        height: 22px;
        position: relative;
        justify-content: center;
    }
    .circuit-beam {
        width: 2px;
        height: 100%;
        background: linear-gradient(180deg, #38bdf8 0%, rgba(56, 189, 248, 0.15) 100%);
    }
    .circuit-dot {
        position: absolute;
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: #38bdf8;
        box-shadow: 0 0 8px #38bdf8;
    }

    /* 액션 뱃지 */
    .action-tag {
        font-family: 'Orbitron', monospace;
        font-size: 0.7rem;
        font-weight: 800;
        letter-spacing: 0.5px;
        display: inline-block;
        margin-right: 6px;
    }
    .action-evo { color: #10b981; }
    .action-dev { color: #60a5fa; }
    .action-origin { color: #38bdf8; }

    /* 일반 버튼 스타일링 */
    .stButton > button {
        background-color: #0d1527 !important;
        color: #f1f5f9 !important;
        border: 1px solid rgba(56, 189, 248, 0.25) !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-size: 0.8rem !important;
        transition: all 0.15s ease;
    }
    .stButton > button:hover {
        background-color: #1e293b !important;
        border-color: #38bdf8 !important;
        box-shadow: 0 0 10px rgba(56, 189, 248, 0.3) !important;
    }

    /* 도감 영웅 프로필 카드 */
    .profile-hero-card {
        background: rgba(10, 16, 32, 0.85);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 16px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
        display: flex;
        gap: 18px;
        align-items: center;
        flex-wrap: wrap;
    }
    .profile-portrait {
        width: 80px;
        height: 80px;
        border-radius: 12px;
        background: #060a14;
        border: 2px solid rgba(56, 189, 248, 0.4);
        padding: 3px;
        flex-shrink: 0;
    }

    /* 진화 관계 미니 카드 */
    .evo-relation-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
        gap: 10px;
        margin-top: 8px;
        margin-bottom: 16px;
    }
    .evo-rel-card {
        background: rgba(8, 14, 28, 0.7);
        border: 1px solid rgba(56, 189, 248, 0.18);
        border-radius: 8px;
        padding: 10px;
        display: flex;
        align-items: center;
        gap: 10px;
        transition: all 0.15s ease;
    }
    .evo-rel-card:hover {
        border-color: rgba(56, 189, 248, 0.45);
        background: rgba(15, 23, 42, 0.8);
    }

    /* 스킬 검색 카드 & 배지 */
    .scope-badge-aoe {
        background: rgba(244, 63, 94, 0.18);
        color: #fda4af;
        border: 1px solid rgba(244, 63, 94, 0.4);
        font-size: 0.65rem;
        font-family: 'Orbitron', monospace;
        font-weight: 700;
        padding: 2px 6px;
        border-radius: 4px;
    }
    .scope-badge-single {
        background: rgba(56, 189, 248, 0.12);
        color: #7dd3fc;
        border: 1px solid rgba(56, 189, 248, 0.3);
        font-size: 0.65rem;
        font-family: 'Orbitron', monospace;
        font-weight: 700;
        padding: 2px 6px;
        border-radius: 4px;
    }
    .cat-badge {
        background: rgba(168, 85, 247, 0.15);
        color: #d8b4fe;
        border: 1px solid rgba(168, 85, 247, 0.35);
        font-size: 0.65rem;
        font-family: 'Orbitron', monospace;
        font-weight: 700;
        padding: 2px 6px;
        border-radius: 4px;
    }

    .teacher-card {
        background: rgba(10, 16, 30, 0.75);
        border: 1px solid rgba(56, 189, 248, 0.16);
        border-radius: 8px;
        padding: 10px 12px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 8px;
        transition: all 0.15s ease;
    }
    .teacher-card:hover {
        border-color: rgba(56, 189, 248, 0.45);
        background: rgba(15, 23, 42, 0.85);
    }
    .learn-lv-badge {
        background: linear-gradient(135deg, rgba(56, 189, 248, 0.2) 0%, rgba(14, 165, 233, 0.3) 100%);
        border: 1px solid #38bdf8;
        color: #e0f2fe;
        font-family: 'Orbitron', monospace;
        font-size: 0.76rem;
        font-weight: 800;
        padding: 3px 8px;
        border-radius: 6px;
        letter-spacing: 0.5px;
    }

    /* 스펙 & 스킬 정보 그리드 */
    .spec-meta-wrap {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));
        gap: 8px;
        margin-bottom: 12px;
    }
    .spec-meta-chip {
        background: #090e1c;
        border: 1px solid rgba(56, 189, 248, 0.2);
        border-radius: 6px;
        padding: 6px 10px;
        text-align: center;
    }
    .spec-meta-label {
        font-size: 0.65rem;
        color: #64748b;
        font-family: 'Orbitron', monospace;
        letter-spacing: 0.5px;
    }
    .spec-meta-val {
        font-size: 0.95rem;
        font-weight: 700;
        color: #38bdf8;
        font-family: 'Orbitron', monospace;
        margin-top: 2px;
    }

    .stat-matrix-table {
        width: 100%;
        border-collapse: collapse;
        font-family: 'Orbitron', monospace;
        font-size: 0.74rem;
        margin-bottom: 14px;
    }
    .stat-matrix-table th {
        background: rgba(15, 23, 42, 0.85);
        color: #94a3b8;
        padding: 6px 8px;
        border: 1px solid rgba(56, 189, 248, 0.15);
        text-align: center;
        font-weight: 700;
    }
    .stat-matrix-table td {
        padding: 6px 8px;
        border: 1px solid rgba(56, 189, 248, 0.1);
        text-align: center;
        color: #e2e8f0;
        background: rgba(9, 14, 28, 0.5);
    }
    .stat-matrix-table tr:hover td {
        background: rgba(56, 189, 248, 0.08);
    }
    .stat-hl {
        color: #38bdf8 !important;
        font-weight: 700;
    }

    .skill-card-sig {
        background: linear-gradient(135deg, rgba(245, 158, 11, 0.08) 0%, rgba(11, 18, 33, 0.85) 100%);
        border: 1px solid rgba(245, 158, 11, 0.35);
        border-radius: 8px;
        padding: 10px 14px;
        margin-bottom: 10px;
    }
    .skill-card-inherit {
        background: rgba(9, 14, 28, 0.7);
        border: 1px solid rgba(56, 189, 248, 0.15);
        border-radius: 6px;
        padding: 8px 12px;
        margin-bottom: 6px;
    }
    .skill-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 4px;
        flex-wrap: wrap;
        gap: 6px;
    }
    .skill-name {
        font-size: 0.9rem;
        font-weight: 700;
        color: #ffffff;
    }
    .skill-desc {
        font-size: 0.76rem;
        color: #cbd5e1;
        line-height: 1.45;
    }
    .skill-badge-sig {
        background: rgba(245, 158, 11, 0.2);
        color: #fbbf24;
        border: 1px solid rgba(245, 158, 11, 0.4);
        font-size: 0.65rem;
        font-family: 'Orbitron', monospace;
        padding: 2px 6px;
        border-radius: 4px;
    }
    .skill-badge-lv {
        background: rgba(56, 189, 248, 0.15);
        color: #38bdf8;
        border: 1px solid rgba(56, 189, 248, 0.3);
        font-size: 0.68rem;
        font-family: 'Orbitron', monospace;
        font-weight: 700;
        padding: 2px 6px;
        border-radius: 4px;
    }
    .skill-props {
        display: inline-flex;
        gap: 6px;
        font-family: 'Orbitron', monospace;
        font-size: 0.68rem;
        color: #94a3b8;
    }

    .mech-guide-box {
        background: rgba(30, 41, 59, 0.35);
        border-left: 3px solid #38bdf8;
        border-radius: 0 6px 6px 0;
        padding: 10px 14px;
        margin-top: 12px;
        font-size: 0.74rem;
        color: #94a3b8;
        line-height: 1.55;
    }

    .ban-item-card {
        background: #090e1c;
        border: 1px solid rgba(244, 63, 94, 0.25);
        border-radius: 6px;
        padding: 6px 10px;
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 6px;
    }
</style>
""", unsafe_allow_html=True)

# --- 3-1. 오버레이 모드 전용 CSS (좁은 창, 촘촘한 배치) ---
if OVERLAY:
    st.markdown("""
<style>
    header[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stExpandSidebarButton"],
    [data-testid="stSidebarCollapseButton"], [data-testid="stToolbar"] {
        display: none !important;
    }
    .main .block-container, [data-testid="stMainBlockContainer"] {
        padding: 1rem 0.6rem 2rem 0.6rem !important;
        max-width: 100% !important;
    }
    /* 좁은 창에서도 열(column)을 세로로 쌓지 않고 가로 배치 유지 */
    [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0.4rem !important; }
    [data-testid="stColumn"] { min-width: 0 !important; }
    .overlay-title {
        font-family: 'Orbitron', monospace; font-size: 0.72rem; font-weight: 800;
        letter-spacing: 1.5px; color: #38bdf8; margin: 0 0 4px 2px;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 2px; padding: 3px; margin-bottom: 8px; }
    .stTabs [data-baseweb="tab"] { font-size: 0.68rem !important; padding: 5px 7px !important; letter-spacing: 0; }
    .telemetry-board { padding: 6px 8px; margin: 6px 0 8px 0; gap: 6px; grid-template-columns: repeat(3, 1fr); }
    .tele-item { padding-left: 6px; }
    .tele-title { font-size: 0.55rem; letter-spacing: 0; }
    .tele-val { font-size: 0.9rem; }
    .node-card { padding: 6px 8px; gap: 8px; border-radius: 8px; }
    .node-idx { width: 22px; font-size: 0.68rem; letter-spacing: 0; white-space: nowrap; }
    .node-card > div:last-child { white-space: nowrap; font-size: 0.62rem !important; }
    [data-testid="stVerticalBlock"] { gap: 0.5rem !important; }
    [data-testid="stExpander"] details summary { padding: 2px 8px !important; min-height: 0 !important; }
    [data-testid="stExpander"] details summary p { font-size: 0.68rem !important; }
    [data-testid="stExpander"] details { border-radius: 6px !important; }
    .digi-thumb-wrap { width: 34px; height: 34px; border-radius: 7px; }
    .mon-name-main { font-size: 0.9rem; }
    .mon-name-en { font-size: 0.68rem; margin-left: 4px; }
    .action-tag { font-size: 0.6rem !important; padding: 1px 5px !important; }
    .hud-badge { font-size: 0.6rem !important; padding: 1px 5px !important; }
    .stat-bar { gap: 3px; margin-top: 3px; }
    .stat-pill { font-size: 0.62rem !important; }
    .circuit-link { height: 8px !important; margin: 0 !important; }
    .swap-btn-wrap button { margin-top: 24px !important; height: 38px !important; padding: 0 !important; }
    .stButton button { padding: 2px 6px !important; min-height: 32px !important; font-size: 0.75rem !important; }
    .profile-hero-card { padding: 10px !important; gap: 10px !important; }
    .profile-portrait { width: 64px !important; height: 64px !important; }
</style>
""", unsafe_allow_html=True)

# --- 4. 세션 상태 기본값 초기화 ---
if 'lang' not in st.session_state:
    st.session_state.lang = "EN"
if 'blocked_list' not in st.session_state:
    st.session_state.blocked_list = []
if 'exclude_hm' not in st.session_state:
    st.session_state.exclude_hm = False
if 'selected_digi_search' not in st.session_state:
    st.session_state.selected_digi_search = "WarGreymon"
if 'selected_skill_search' not in st.session_state:
    st.session_state.selected_skill_search = "acceleration boost"

# --- 5. 초상화 이미지 로더 ---
@st.cache_data
def get_digimon_img_data(name):
    slug = portrait_slug(name)
    local_path = os.path.join(BASE_DIR, "assets", "portraits", f"{slug}.png")
    if os.path.exists(local_path):
        with open(local_path, "rb") as img_f:
            b64 = base64.b64encode(img_f.read()).decode('utf-8')
            return f"data:image/png;base64,{b64}"

    return f"https://www.grindosaur.com/img/games/digimon-story-cyber-sleuth/icons/{slug}-icon.png"

# --- 6. 데이터 로딩 (로직은 digimon_core.py) ---
@st.cache_data
def load_all_data():
    return core.load_all_data(BASE_DIR)

all_digimon_list, stage_map, attr_map, req_map, g_undirected, digimon_stats, digimon_skills, hm_mon_set, nx_mon_set, evo_from_map, evo_to_map, all_skills_dict = load_all_data()

def ban_digimon(mon_name):
    if mon_name not in st.session_state.blocked_list:
        st.session_state.blocked_list.append(mon_name)

def unban_digimon(mon_name):
    if mon_name in st.session_state.blocked_list:
        st.session_state.blocked_list.remove(mon_name)

def reset_blocked():
    st.session_state.blocked_list = []

# --- 8. 사이드바 구성 (언어, 필터, 차단 목록) ---
# 오버레이 모드에서는 사이드바 대신 화면 맨 위 접이식 ⚙ 패널에 같은 내용을 넣습니다.
if OVERLAY:
    st.markdown("<div class='overlay-title'>⚡ CYBER SLEUTH // OVERLAY</div>", unsafe_allow_html=True)
    # key가 있어야 언어를 바꿔 제목이 달라져도 패널이 열린 상태를 유지함
    side = st.expander(LOCALE_TEXT.get(st.session_state.lang, LOCALE_TEXT["EN"]).get("overlay_settings", "⚙ Settings"),
                       key="overlay_settings_panel")
else:
    side = st.sidebar

def on_lang_change():
    val = st.session_state.get("lang_radio_widget", "English (EN)")
    st.session_state.lang = "KO" if "KO" in val else "EN"

cur_lang_idx = 0 if st.session_state.lang == "KO" else 1
side.radio(
    "🌐 LANGUAGE",
    ["한국어 (KO)", "English (EN)"],
    index=cur_lang_idx,
    key="lang_radio_widget",
    on_change=on_lang_change
)
st.session_state.lang = "KO" if "KO" in st.session_state.get("lang_radio_widget", "English (EN)") else "EN"
L = LOCALE_TEXT.get(st.session_state.lang, LOCALE_TEXT["EN"])

# 라우터 필터 (Hacker's Memory 조건 필터만 유지)
side.markdown(f"<div style='font-family:Orbitron; font-size:0.85rem; font-weight:800; color:#38bdf8; letter-spacing:1px; margin-top:16px;'>{L['filter_title']}</div>", unsafe_allow_html=True)
exclude_hm = side.checkbox(L['filter_exclude_hm'], value=st.session_state.exclude_hm, key='exclude_hm_cb')
st.session_state.exclude_hm = exclude_hm

# 필터 적용된 디지몬 목록 (NX는 제외)
excluded_filter_set = set(nx_mon_set)
if exclude_hm:
    excluded_filter_set.update(hm_mon_set)

digimon_list = [m for m in all_digimon_list if m not in excluded_filter_set]

# 출발 / 목표 디지몬 영속 세션 상태 관리
if "start_mon" not in st.session_state or st.session_state.start_mon not in digimon_list:
    st.session_state.start_mon = "Keramon" if "Keramon" in digimon_list else digimon_list[0]
if "target_mon" not in st.session_state or st.session_state.target_mon not in digimon_list:
    st.session_state.target_mon = "Angewomon" if "Angewomon" in digimon_list else digimon_list[1]

def set_start_digimon(mon):
    st.session_state.start_mon = mon

def set_target_digimon(mon):
    st.session_state.target_mon = mon

def set_guide_digimon(mon):
    st.session_state.selected_digi_search = mon

# 사이드바 차단 목록 (퇴화 우회용)
side.markdown(f"<div style='font-family:Orbitron; font-size:0.85rem; font-weight:800; color:#38bdf8; letter-spacing:1px; margin-top:20px;'>{L['sidebar_title']}</div>", unsafe_allow_html=True)
side.markdown(f"<div style='font-size:0.75rem; color:#64748b; margin-bottom:12px;'>{L['sidebar_desc']}</div>", unsafe_allow_html=True)

if st.session_state.blocked_list:
    for b_mon in list(st.session_state.blocked_list):
        b_name = f"{KO_NAME_DICT.get(b_mon, b_mon)}" if st.session_state.lang == "KO" else b_mon
        b_img = get_digimon_img_data(b_mon)
        
        sb1, sb2 = side.columns([4, 2])
        with sb1:
            st.markdown(
                f"<div class='ban-item-card'>"
                f"<img src='{b_img}' style='width:24px; height:24px; border-radius:4px;'>"
                f"<div style='font-size:0.8rem; font-weight:600; color:#e2e8f0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;'>{b_name}</div>"
                f"</div>",
                unsafe_allow_html=True
            )
        with sb2:
            st.button(L["unban_btn"], key=f"unban_sb_{b_mon}", on_click=unban_digimon, args=(b_mon,), use_container_width=True)
            
    side.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    side.button(L["reset_btn"], on_click=reset_blocked, use_container_width=True)
else:
    side.info(L["sidebar_empty"])

# --- 9. 공통 헬퍼 함수 ---
def specs_label(name):
    return f"📊 {L['specs_short']}" if OVERLAY else f"📊 {name} // {L['specs_expander']}"

EVO_COLS = 2 if OVERLAY else 4  # 도감 진화 계통도 한 줄 카드 수

def format_mon_display(mon):
    if st.session_state.lang == "KO":
        ko = KO_NAME_DICT.get(mon, mon)
        return f"{ko} ({mon})" if ko != mon else mon
    else:
        return mon

def get_stage_cls(stg):
    if stg in ['Baby', 'In-Training']: return 'stg-baby'
    if stg == 'Rookie': return 'stg-rookie'
    if stg == 'Champion': return 'stg-champion'
    if stg == 'Ultimate': return 'stg-ultimate'
    if stg == 'Mega': return 'stg-mega'
    if stg in ['Ultra', 'Armor']: return 'stg-ultra'
    return 'stg-unknown'

def get_attr_cls(attr):
    if attr == 'Vaccine': return 'attr-vac'
    if attr == 'Data': return 'attr-data'
    if attr == 'Virus': return 'attr-vir'
    return 'attr-free'

fallback_svg = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='48' height='48' viewBox='0 0 24 24' fill='none' stroke='%2338bdf8' stroke-width='2'%3E%3Crect width='18' height='18' x='3' y='3' rx='2'/%3E%3Ccircle cx='9' cy='9' r='2'/%3E%3Cpath d='m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21'/%3E%3C/svg%3E"

def render_digimon_details_component(mon):
    stats = digimon_stats.get(mon, {})
    skills = digimon_skills.get(mon, {'signature': [], 'inheritable': []})
    
    stg_raw = stats.get('Stage', stage_map.get(mon, 'Unknown'))
    attr_raw = stats.get('Attribute', attr_map.get(mon, 'Neutral'))
    type_raw = stats.get('Type', 'Unknown')
    
    mem = stats.get('Memory', 0)
    slots = stats.get('Equip Slots', 0)
    num = stats.get('Number', 0)
    
    # 1. 메타 태그 바
    meta_html = (
        f'<div class="spec-meta-wrap">'
        f'<div class="spec-meta-chip"><div class="spec-meta-label">{L["number_label"]}</div><div class="spec-meta-val">#{num:03d}</div></div>'
        f'<div class="spec-meta-chip"><div class="spec-meta-label">{L["type_label"]}</div><div class="spec-meta-val">{type_raw}</div></div>'
        f'<div class="spec-meta-chip"><div class="spec-meta-label">{L["memory_label"]}</div><div class="spec-meta-val">{mem} <span style="font-size:0.65rem; color:#64748b;">MEM</span></div></div>'
        f'<div class="spec-meta-chip"><div class="spec-meta-label">{L["equip_label"]}</div><div class="spec-meta-val">{slots} <span style="font-size:0.65rem; color:#64748b;">SLOTS</span></div></div>'
        f'</div>'
    )
    
    # 2. 기본 스탯 매트릭스 (Lv 1, 50, 99)
    lv1 = stats.get('lv1', {})
    lv50 = stats.get('lv50', {})
    lv99 = stats.get('lv99', {})
    
    stats_table_html = (
        f'<div style="font-family:Orbitron; font-size:0.75rem; font-weight:700; color:#38bdf8; margin:10px 0 6px 0;">{L["stats_title"]}</div>'
        f'<table class="stat-matrix-table">'
        f'<thead><tr><th>LEVEL</th><th>HP</th><th>SP</th><th>ATK</th><th>DEF</th><th>INT</th><th>SPD</th></tr></thead>'
        f'<tbody>'
        f'<tr><td>Lv. 01</td><td>{lv1.get("HP", 0)}</td><td>{lv1.get("SP", 0)}</td><td>{lv1.get("ATK", 0)}</td><td>{lv1.get("DEF", 0)}</td><td>{lv1.get("INT", 0)}</td><td>{lv1.get("SPD", 0)}</td></tr>'
        f'<tr><td>Lv. 50</td><td class="stat-hl">{lv50.get("HP", 0)}</td><td class="stat-hl">{lv50.get("SP", 0)}</td><td class="stat-hl">{lv50.get("ATK", 0)}</td><td class="stat-hl">{lv50.get("DEF", 0)}</td><td class="stat-hl">{lv50.get("INT", 0)}</td><td class="stat-hl">{lv50.get("SPD", 0)}</td></tr>'
        f'<tr><td>Lv. 99</td><td class="stat-hl" style="color:#67e8f9 !important;">{lv99.get("HP", 0)}</td><td class="stat-hl" style="color:#67e8f9 !important;">{lv99.get("SP", 0)}</td><td class="stat-hl" style="color:#67e8f9 !important;">{lv99.get("ATK", 0)}</td><td class="stat-hl" style="color:#67e8f9 !important;">{lv99.get("DEF", 0)}</td><td class="stat-hl" style="color:#67e8f9 !important;">{lv99.get("INT", 0)}</td><td class="stat-hl" style="color:#67e8f9 !important;">{lv99.get("SPD", 0)}</td></tr>'
        f'</tbody></table>'
    )
    
    # 3. 고유 필살기
    sig_html = ""
    if skills['signature']:
        sig_items = []
        for lv, s in skills['signature']:
            pwr_str = f"PWR {s['power']}" if s['power'] > 0 else "SUPPORT"
            sp_str = f"SP {s['sp']}" if s['sp'] > 0 else "SP 0"
            attr_elem = L['attr'].get(s['attr'], s['attr'])
            sig_items.append(
                f'<div class="skill-card-sig">'
                f'<div class="skill-header">'
                f'<div><span class="skill-name">{s["name"]}</span> <span class="skill-badge-sig">{L["sig_skill_badge"]}</span></div>'
                f'<div class="skill-props"><span>{s["type"]}</span> • <span>{attr_elem}</span> • <span>{pwr_str}</span> • <span>{sp_str}</span></div>'
                f'</div>'
                f'<div class="skill-desc">{s["desc"]}</div>'
                f'</div>'
            )
        sig_html = f'<div style="font-family:Orbitron; font-size:0.75rem; font-weight:700; color:#fbbf24; margin:10px 0 6px 0;">{L["sig_skill_title"]}</div>' + "".join(sig_items)
    
    # 4. 레벨별 습득 계승기
    inherit_html = ""
    if skills['inheritable']:
        inh_items = []
        sorted_inh = sorted(skills['inheritable'], key=lambda x: x[0])
        for lv, s in sorted_inh:
            pwr_str = f"PWR {s['power']}" if s['power'] > 0 else "SUPPORT"
            sp_str = f"SP {s['sp']}" if s['sp'] > 0 else "SP 0"
            attr_elem = L['attr'].get(s['attr'], s['attr'])
            inh_items.append(
                f'<div class="skill-card-inherit">'
                f'<div class="skill-header">'
                f'<div><span class="skill-badge-lv">Lv.{lv:02d}</span> <span class="skill-name" style="font-size:0.85rem;">{s["name"]}</span> <span class="hud-badge" style="background:rgba(56,189,248,0.1); color:#7dd3fc; font-size:0.65rem;">{s["type"]}</span> <span class="hud-badge" style="background:rgba(148,163,184,0.1); color:#94a3b8; font-size:0.65rem;">{attr_elem}</span></div>'
                f'<div class="skill-props"><span>{pwr_str}</span> • <span>{sp_str}</span></div>'
                f'</div>'
                f'<div class="skill-desc">{s["desc"]}</div>'
                f'</div>'
            )
        inherit_html = f'<div style="font-family:Orbitron; font-size:0.75rem; font-weight:700; color:#38bdf8; margin:12px 0 6px 0;">{L["inherit_skills_title"]}</div>' + "".join(inh_items)
    
    # 5. 스킬 계승 메커니즘 안내
    guide_html = (
        f'<div class="mech-guide-box">'
        f'<div style="font-weight:700; color:#38bdf8; margin-bottom:3px;">{L["skill_mech_title"]}</div>'
        f'{L["skill_mech_desc"]}'
        f'</div>'
    )
    
    full_html = f'<div style="padding:4px 2px;">{meta_html}{stats_table_html}{sig_html}{inherit_html}{guide_html}</div>'
    st.markdown(full_html, unsafe_allow_html=True)

# --- 9-1. 진행 체크리스트 (경로 고정) ---
def pin_route(start, target, path):
    st.session_state.pin_seq = st.session_state.get("pin_seq", 0) + 1
    st.session_state.pinned_route = {
        "id": st.session_state.pin_seq, "rev": 0, "start": start, "target": target,
        "steps": [list(step) for step in path[1:]],  # [mon, 'Evolve'|'Devolve', cost], 출발 지점 제외
        "done": [False] * (len(path) - 1),
    }

def unpin_route():
    st.session_state.pop("pinned_route", None)

def clear_pinned_checks():
    pr = st.session_state.get("pinned_route")
    if pr:
        pr["done"] = [False] * len(pr["steps"])
        pr["rev"] += 1  # 새 체크박스 키를 써서 화면의 체크도 함께 지움

def on_pin_check(i, key):
    pr = st.session_state.get("pinned_route")
    if pr and i < len(pr["done"]):
        pr["done"][i] = bool(st.session_state.get(key))

def pinned_step_label(i, mon, move):
    name = KO_NAME_DICT.get(mon, mon) if st.session_state.lang == "KO" else mon
    label = f"{i + 1:02d} {'▲' if move == 'Evolve' else '▼'} {name}"
    if move == "Evolve":
        reqs = core.format_requirements(core.evolution_requirements(mon, req_map))
        if reqs:
            label += f" — {reqs}"
    return label

def current_route():
    """(cost, path) for the selected start/target with bans and filters, or (None, None)."""
    s, t = st.session_state.start_mon, st.session_state.target_mon
    if s == t:
        return None, None
    blocked_total_set = set(st.session_state.blocked_list).union(excluded_filter_set)
    return find_optimal_path(g_undirected, s, t, stage_map, req_map, blocked_total_set)

def pinned_is_current(pr, start, target, path):
    """Pinned route is the one shown now: same start/target and same steps (bans/filters included)."""
    return (pr["start"], pr["target"]) == (start, target) and core.route_matches(pr["steps"], path)

def render_pinned_route():
    pr = st.session_state.get("pinned_route")
    if not pr or not pr["steps"]:
        return
    steps, done = pr["steps"], pr["done"]
    n_done = sum(done)
    with st.container(border=True):
        st.markdown(f"<div style='font-family:Orbitron; font-size:0.75rem; font-weight:800; color:#fbbf24; letter-spacing:1px;'>{L['pinned_title']}</div>", unsafe_allow_html=True)
        st.progress(n_done / len(steps), text=L["pinned_progress"].format(done=n_done, total=len(steps)))
        nxt = core.next_open_step(done)
        if nxt is None:
            st.success(L["pinned_done"])
        else:
            st.markdown(f"<div style='font-size:0.85rem; font-weight:700; color:#67e8f9;'>{L['pinned_next'].format(step=pinned_step_label(nxt, *steps[nxt][:2]))}</div>", unsafe_allow_html=True)
        for i, (mon, move, _cost) in enumerate(steps):
            key = f"pin_chk_{pr['id']}_{pr['rev']}_{i}"
            st.checkbox(pinned_step_label(i, mon, move), value=done[i], key=key, on_change=on_pin_check, args=(i, key))
        b1, b2 = st.columns(2)
        with b1:
            st.button(L["pinned_reset_btn"], key="pin_clear_btn", on_click=clear_pinned_checks, use_container_width=True)
        with b2:
            st.button(L["unpin_route_btn"], key="pin_unpin_btn", on_click=unpin_route, use_container_width=True)
        if not pinned_is_current(pr, st.session_state.start_mon, st.session_state.target_mon, current_route()[1]):
            st.caption(L["pinned_differs"])

# --- 10. 메인 배너 ---
if not OVERLAY:
    st.markdown(f"""
    <div class="cyber-banner">
        <div class="cyber-title">{L['sys_title']}</div>
        <div class="cyber-sub">{L['sys_sub']}</div>
    </div>
    """, unsafe_allow_html=True)

# --- 11. 메인 상단 3대 메뉴 탭 ---
_nav_sfx = "_short" if OVERLAY else ""
tab_labels = [
    f"🔀 {L['nav_router' + _nav_sfx]}",
    f"📖 {L['nav_digimon_search' + _nav_sfx]}",
    f"⚡ {L['nav_skill_search' + _nav_sfx]}"
]

tab_router, tab_digi, tab_skill = st.tabs(tab_labels)

# ==============================================================================
# TAB 1: 🔀 진화/퇴화 경로 탐색 (Evolution Router)
# ==============================================================================
with tab_router:
    render_pinned_route()

    col_start, col_swap, col_target = st.columns([10, 1.8, 10], vertical_alignment="center")

    start_idx = digimon_list.index(st.session_state.start_mon) if st.session_state.start_mon in digimon_list else 0
    target_idx = digimon_list.index(st.session_state.target_mon) if st.session_state.target_mon in digimon_list else 1

    def on_router_start_change():
        k = f"router_start_sb_{st.session_state.start_mon}_{st.session_state.lang}"
        if k in st.session_state:
            st.session_state.start_mon = st.session_state[k]

    def on_router_target_change():
        k = f"router_target_sb_{st.session_state.target_mon}_{st.session_state.lang}"
        if k in st.session_state:
            st.session_state.target_mon = st.session_state[k]

    def swap_router_mon():
        s = st.session_state.start_mon
        t = st.session_state.target_mon
        st.session_state.start_mon = t
        st.session_state.target_mon = s

    with col_start:
        st.selectbox(
            L["start_label"],
            digimon_list,
            index=start_idx,
            format_func=format_mon_display,
            key=f"router_start_sb_{st.session_state.start_mon}_{st.session_state.lang}",
            on_change=on_router_start_change
        )

    with col_swap:
        st.markdown('<div class="swap-btn-wrap">', unsafe_allow_html=True)
        st.button("⇄", on_click=swap_router_mon, help=L["swap_tooltip"], use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_target:
        st.selectbox(
            L["target_label"],
            digimon_list,
            index=target_idx,
            format_func=format_mon_display,
            key=f"router_target_sb_{st.session_state.target_mon}_{st.session_state.lang}",
            on_change=on_router_target_change
        )

    start_mon = st.session_state.start_mon
    target_mon = st.session_state.target_mon

    if start_mon == target_mon:
        st.warning(L["same_alert"])
    else:
        cost_opt, path_opt = current_route()

        if path_opt:
            evo_count = sum(1 for _, move, _ in path_opt if move == "Evolve")
            dev_count = sum(1 for _, move, _ in path_opt if move == "Devolve")
            total_steps = len(path_opt) - 1

            # 텔레메트리 요약 바
            st.markdown(f"""
            <div class="telemetry-board">
                <div class="tele-item">
                    <div class="tele-title">{L['total_steps'].upper()}</div>
                    <div class="tele-val">{total_steps:02d} <span style="font-size:0.8rem; color:#64748b;">{L['steps_unit']}</span></div>
                </div>
                <div class="tele-item">
                    <div class="tele-title">{L['effort_score'].upper()}</div>
                    <div class="tele-val">{cost_opt:02d} <span style="font-size:0.8rem; color:#64748b;">{L['score_unit']}</span></div>
                </div>
                <div class="tele-item">
                    <div class="tele-title">{L['flow_breakdown'].upper()}</div>
                    <div class="tele-sub" style="font-family:'Orbitron', monospace; font-size:0.85rem; font-weight:700; color:#e2e8f0; margin-top:5px;">
                        {L['flow_fmt'].format(evo=evo_count, dev=dev_count)}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # 경로 고정 버튼 (지금 경로가 이미 고정돼 있으면 숨김. 밴·필터로 경로가 바뀌면 다시 보임)
            pinned = st.session_state.get("pinned_route")
            if not pinned or not pinned_is_current(pinned, start_mon, target_mon, path_opt):
                st.button(L["pin_route_btn"], key="pin_route_btn", on_click=pin_route,
                          args=(start_mon, target_mon, path_opt), use_container_width=True)

            # 타임라인 카드 및 스펙/스킬 확장 렌더링
            for idx, (mon, move, c) in enumerate(path_opt):
                raw_stg = stage_map.get(mon, 'Unknown')
                raw_attr = attr_map.get(mon, 'Neutral')
                stg = L["stage"].get(raw_stg, raw_stg)
                attr = L["attr"].get(raw_attr, raw_attr)
                
                d_name = KO_NAME_DICT.get(mon, mon) if st.session_state.lang == "KO" else mon
                sub_name = f"{mon}" if st.session_state.lang == "KO" and mon in KO_NAME_DICT else ""
                img_url = get_digimon_img_data(mon)
                
                stage_cls = get_stage_cls(raw_stg)
                attr_cls = get_attr_cls(raw_attr)

                # 연결선
                if idx > 0:
                    st.markdown('<div class="circuit-link"><div class="circuit-beam"></div><div class="circuit-dot"></div></div>', unsafe_allow_html=True)

                # 스탯 요구치 칩
                req_pills_html = ""
                if move == "Evolve":
                    req = req_map.get(mon, {})
                    stat_pills = []
                    for k in ['Level', 'HP', 'SP', 'ATK', 'DEF', 'INT', 'SPD', 'ABI']:
                        if req.get(k, 0) > 0:
                            stat_pills.append(f'<span class="stat-pill"><span class="stat-k">{k.upper()}</span><span class="stat-v">{req[k]}</span></span>')
                    if req.get('CAM', 0) > 0:
                        stat_pills.append(f'<span class="stat-pill"><span class="stat-k">CAM</span><span class="stat-v">{req["CAM"]}%</span></span>')
                    
                    req_pills_html = "".join(stat_pills)
                    if req.get('Extra'):
                        req_pills_html += f'<span class="stat-pill stat-extra"><span class="stat-k">REQ</span><span class="stat-v">{req["Extra"]}</span></span>'
                    if req_pills_html:
                        req_pills_html = f'<div class="stat-bar">{req_pills_html}</div>'

                cost_label = f"+{c} LV" if move == "Evolve" else "+1 STEP"

                # 0번: 시작 지점 카드
                if idx == 0:
                    card_html = (
                        f'<div class="node-card node-start">'
                        f'<div class="node-idx">00</div>'
                        f'<div class="digi-thumb-wrap">'
                        f'<img src="{img_url}" class="digi-thumb-img" onerror="this.onerror=null;this.src=\'{fallback_svg}\';">'
                        f'</div>'
                        f'<div style="flex-grow:1;">'
                        f'<div>'
                        f'<span class="action-tag action-origin">{L["start_point"]}</span>'
                        f'<span class="mon-name-main">{d_name}</span>'
                        f'<span class="mon-name-en">{sub_name}</span>'
                        f'<span class="hud-badge {stage_cls}">{stg}</span> '
                        f'<span class="hud-badge {attr_cls}">{attr}</span>'
                        f'</div>'
                        f'</div>'
                        f'<div style="font-family:\'Orbitron\', monospace; font-size:0.75rem; color:#38bdf8; font-weight:700;">START</div>'
                        f'</div>'
                    )
                    st.markdown(card_html, unsafe_allow_html=True)
                    with st.expander(specs_label(d_name)):
                        render_digimon_details_component(mon)

                # 1번 이후: 진화 / 퇴화 카드
                else:
                    action_label = L["evolve"] if move == "Evolve" else L["devolve"]
                    action_cls = "action-evo" if move == "Evolve" else "action-dev"
                    node_cls = "node-evo" if move == "Evolve" else "node-dev"

                    if move == "Devolve":
                        card_col, btn_col = st.columns([6.2, 1.2])
                        with card_col:
                            card_html = (
                                f'<div class="node-card {node_cls}">'
                                f'<div class="node-idx">{idx:02d}</div>'
                                f'<div class="digi-thumb-wrap">'
                                f'<img src="{img_url}" class="digi-thumb-img" onerror="this.onerror=null;this.src=\'{fallback_svg}\';">'
                                f'</div>'
                                f'<div style="flex-grow:1;">'
                                f'<div>'
                                f'<span class="action-tag {action_cls}">{action_label}</span>'
                                f'<span class="mon-name-main">{d_name}</span>'
                                f'<span class="mon-name-en">{sub_name}</span>'
                                f'<span class="hud-badge {stage_cls}">{stg}</span> '
                                f'<span class="hud-badge {attr_cls}">{attr}</span>'
                                f'</div>'
                                f'{req_pills_html}'
                                f'</div>'
                                f'<div style="font-family:\'Orbitron\', monospace; font-size:0.75rem; color:#64748b; font-weight:700;">{cost_label}</div>'
                                f'</div>'
                            )
                            st.markdown(card_html, unsafe_allow_html=True)

                        with btn_col:
                            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                            st.button(L["ban_btn"], key=f"ban_{mon}_{idx}", on_click=ban_digimon, args=(mon,), use_container_width=True)

                    else:
                        card_html = (
                            f'<div class="node-card {node_cls}">'
                            f'<div class="node-idx">{idx:02d}</div>'
                            f'<div class="digi-thumb-wrap">'
                            f'<img src="{img_url}" class="digi-thumb-img" onerror="this.onerror=null;this.src=\'{fallback_svg}\';">'
                            f'</div>'
                            f'<div style="flex-grow:1;">'
                            f'<div>'
                            f'<span class="action-tag {action_cls}">{action_label}</span>'
                            f'<span class="mon-name-main">{d_name}</span>'
                            f'<span class="mon-name-en">{sub_name}</span>'
                            f'<span class="hud-badge {stage_cls}">{stg}</span> '
                            f'<span class="hud-badge {attr_cls}">{attr}</span>'
                            f'</div>'
                            f'{req_pills_html}'
                            f'</div>'
                            f'<div style="font-family:\'Orbitron\', monospace; font-size:0.75rem; color:#64748b; font-weight:700;">{cost_label}</div>'
                            f'</div>'
                        )
                        st.markdown(card_html, unsafe_allow_html=True)

                    with st.expander(specs_label(d_name)):
                        render_digimon_details_component(mon)

        else:
            st.error(L["no_path_overlay"] if OVERLAY else L["no_path"])


# ==============================================================================
# TAB 2: 📖 디지몬 도감 검색 (Digimon Encyclopedia / Field Guide)
# ==============================================================================
with tab_digi:
    # 도감 번호순(#001~)으로 정렬된 전체 디지몬 목록 (진화 관계가 없는 NX 디지몬 5종도 포함해 341종)
    guide_digimon_list = sorted(set(digimon_stats) | set(all_digimon_list), key=lambda m: (digimon_stats.get(m, {}).get('Number', 9999), m))
    
    if st.session_state.selected_digi_search not in guide_digimon_list:
        st.session_state.selected_digi_search = guide_digimon_list[0]

    cur_idx = guide_digimon_list.index(st.session_state.selected_digi_search)
    
    def format_mon_guide(mon):
        stats = digimon_stats.get(mon, {})
        num = stats.get('Number', 0)
        num_str = f"#{num:03d} " if num > 0 else ""
        if st.session_state.lang == "KO":
            ko = KO_NAME_DICT.get(mon, mon)
            return f"{num_str}{ko} ({mon})" if ko != mon else f"{num_str}{mon}"
        else:
            return f"{num_str}{mon}"

    # 키에 현재 선택값을 넣어 버튼으로 바꾼 선택이 바로 반영되게 함 (경로 탭 셀렉트박스와 같은 방식)
    guide_sb_key = f"digi_search_guide_sb_{st.session_state.selected_digi_search}_{st.session_state.lang}"

    def on_guide_select_change(key=guide_sb_key):
        if key in st.session_state:
            st.session_state.selected_digi_search = st.session_state[key]

    selected_mon = st.selectbox(
        "SELECT DIGIMON",
        guide_digimon_list,
        index=cur_idx,
        format_func=format_mon_guide,
        key=guide_sb_key,
        on_change=on_guide_select_change
    )
    st.session_state.selected_digi_search = selected_mon

    # 선택된 디지몬 프로필 뷰
    stats = digimon_stats.get(selected_mon, {})
    d_name = KO_NAME_DICT.get(selected_mon, selected_mon) if st.session_state.lang == "KO" else selected_mon
    sub_name = f"{selected_mon}" if st.session_state.lang == "KO" and selected_mon in KO_NAME_DICT else ""
    img_url = get_digimon_img_data(selected_mon)
    
    raw_stg = stats.get('Stage', stage_map.get(selected_mon, 'Unknown'))
    raw_attr = stats.get('Attribute', attr_map.get(selected_mon, 'Neutral'))
    type_raw = stats.get('Type', 'Unknown')
    num = stats.get('Number', 0)
    mem = stats.get('Memory', 0)
    slots = stats.get('Equip Slots', 0)
    
    stg = L["stage"].get(raw_stg, raw_stg)
    attr = L["attr"].get(raw_attr, raw_attr)
    stage_cls = get_stage_cls(raw_stg)
    attr_cls = get_attr_cls(raw_attr)

    # 프로필 히어로 카드
    st.markdown(f"""
    <div class="profile-hero-card">
        <img src="{img_url}" class="profile-portrait" onerror="this.onerror=null;this.src='{fallback_svg}';">
        <div style="flex-grow:1;">
            <div style="font-family:'Orbitron', monospace; font-size:0.75rem; color:#38bdf8; font-weight:700;">NO. {num:03d}</div>
            <div style="font-size:1.45rem; font-weight:800; color:#ffffff; margin:2px 0;">{d_name} <span style="font-size:0.95rem; color:#94a3b8; font-weight:500;">{sub_name}</span></div>
            <div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:6px;">
                <span class="hud-badge {stage_cls}">{stg}</span>
                <span class="hud-badge {attr_cls}">{attr}</span>
                <span class="hud-badge" style="background:rgba(56,189,248,0.12); color:#7dd3fc; border:1px solid rgba(56,189,248,0.3);">{type_raw}</span>
                <span class="hud-badge" style="background:rgba(148,163,184,0.12); color:#cbd5e1; border:1px solid rgba(148,163,184,0.3);">{mem} MEM</span>
                <span class="hud-badge" style="background:rgba(148,163,184,0.12); color:#cbd5e1; border:1px solid rgba(148,163,184,0.3);">{slots} SLOTS</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 진화루트 출발/목표 연동 버튼 (경로 탐색에서 빠진 디지몬은 비활성화: 눌러도 기본값으로 되돌아가기 때문)
    routable = selected_mon in digimon_list
    route_help = None if routable else L["not_routable"]
    btn_c1, btn_c2 = st.columns(2)
    with btn_c1:
        if st.button(L["btn_set_start"], key=f"btn_set_start_{selected_mon}", on_click=set_start_digimon, args=(selected_mon,), disabled=not routable, help=route_help, use_container_width=True):
            st.success(L["msg_set_start_success"].format(name=d_name, nav=L['nav_router']))
    with btn_c2:
        if st.button(L["btn_set_target"], key=f"btn_set_target_{selected_mon}", on_click=set_target_digimon, args=(selected_mon,), disabled=not routable, help=route_help, use_container_width=True):
            st.success(L["msg_set_target_success"].format(name=d_name, nav=L['nav_router']))

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # 진화 계통도 (이전 진화 전 & 다음 진화 후)
    st.markdown(f"<div style='font-family:Orbitron; font-size:0.85rem; font-weight:800; color:#38bdf8; letter-spacing:1px; margin-top:14px;'>{L['evo_from_title']}</div>", unsafe_allow_html=True)
    evo_from_list = evo_from_map.get(selected_mon, [])
    if evo_from_list:
        cols_from = st.columns(min(len(evo_from_list), EVO_COLS))
        for i, p_mon in enumerate(evo_from_list):
            with cols_from[i % len(cols_from)]:
                p_img = get_digimon_img_data(p_mon)
                p_name = KO_NAME_DICT.get(p_mon, p_mon) if st.session_state.lang == "KO" else p_mon
                p_stg = L["stage"].get(stage_map.get(p_mon, ''), stage_map.get(p_mon, ''))
                p_attr = L["attr"].get(attr_map.get(p_mon, ''), attr_map.get(p_mon, ''))
                st.markdown(f"""
                <div class="evo-rel-card">
                    <img src="{p_img}" style="width:36px; height:36px; border-radius:6px; border:1px solid rgba(56,189,248,0.3);" onerror="this.onerror=null;this.src='{fallback_svg}';">
                    <div style="overflow:hidden;">
                        <div style="font-size:0.82rem; font-weight:700; color:#f1f5f9; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{p_name}</div>
                        <div style="font-size:0.65rem; color:#94a3b8;">{p_stg} • {p_attr}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                st.button(f"🔍 {p_name}", key=f"goto_from_{p_mon}_{i}", on_click=set_guide_digimon, args=(p_mon,), use_container_width=True)
    else:
        st.info(L["no_evo_from"])

    st.markdown(f"<div style='font-family:Orbitron; font-size:0.85rem; font-weight:800; color:#10b981; letter-spacing:1px; margin-top:18px;'>{L['evo_to_title']}</div>", unsafe_allow_html=True)
    evo_to_list = evo_to_map.get(selected_mon, [])
    if evo_to_list:
        cols_to = st.columns(min(len(evo_to_list), EVO_COLS))
        for i, n_mon in enumerate(evo_to_list):
            with cols_to[i % len(cols_to)]:
                n_img = get_digimon_img_data(n_mon)
                n_name = KO_NAME_DICT.get(n_mon, n_mon) if st.session_state.lang == "KO" else n_mon
                n_stg = L["stage"].get(stage_map.get(n_mon, ''), stage_map.get(n_mon, ''))
                n_attr = L["attr"].get(attr_map.get(n_mon, ''), attr_map.get(n_mon, ''))
                n_req = req_map.get(n_mon, {})
                req_lv = n_req.get('Level', 0)
                req_lv_str = f"Lv.{req_lv}" if req_lv > 0 else ""
                
                st.markdown(f"""
                <div class="evo-rel-card" style="border-left:3px solid #10b981;">
                    <img src="{n_img}" style="width:36px; height:36px; border-radius:6px; border:1px solid rgba(16,185,129,0.4);" onerror="this.onerror=null;this.src='{fallback_svg}';">
                    <div style="overflow:hidden;">
                        <div style="font-size:0.82rem; font-weight:700; color:#f1f5f9; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{n_name}</div>
                        <div style="font-size:0.65rem; color:#10b981; font-weight:700;">{req_lv_str} <span style="color:#94a3b8; font-weight:400;">{n_stg}</span></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                st.button(f"🔍 {n_name}", key=f"goto_to_{n_mon}_{i}", on_click=set_guide_digimon, args=(n_mon,), use_container_width=True)
    else:
        st.info(L["no_evo_to"])

    st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

    # 상세 스펙 및 스킬 정보 렌더링
    render_digimon_details_component(selected_mon)


# ==============================================================================
# TAB 3: ⚡ 스킬 & 계승 검색 (Skill & Inheritance Planner)
# ==============================================================================
with tab_skill:
    if not OVERLAY:
        st.markdown(f"<div style='font-size:0.82rem; color:#94a3b8; margin-bottom:14px;'>{L['skill_mech_desc']}</div>", unsafe_allow_html=True)
    
    # 1. 스킬 필터 툴바 (오버레이: 검색창 한 줄 + 필터 2x2)
    if OVERLAY:
        sk_col1 = st.container()
        sk_col2, sk_col3 = st.columns(2)
        sk_col4, sk_col5 = st.columns(2)
    else:
        sk_col1, sk_col2, sk_col3, sk_col4, sk_col5 = st.columns([3.2, 1.9, 1.8, 1.8, 2.3], vertical_alignment="top")
    
    with sk_col1:
        search_sk_query = st.text_input(
            "🔍 SEARCH SKILL",
            placeholder=L["search_placeholder_skill"],
            key="sk_search_text_input"
        ).strip().lower()
        
    with sk_col2:
        inh_options = [L["inh_only"], L["inh_all"], L["inh_sig"]]
        inh_sel = st.selectbox(L["filter_inheritable"], inh_options, key="sk_filter_inh")
        
    with sk_col3:
        scope_options = [L["scope_all"], L["scope_aoe"], L["scope_single"]]
        scope_sel = st.selectbox(L["filter_scope"], scope_options, key="sk_filter_scope")
        
    with sk_col4:
        # 스킬에 실제로 있는 속성만 표시 (백신/데이터/바이러스/프리는 디지몬 속성이라 스킬 검색 결과가 항상 0건)
        skill_attrs = {sk['attr'] for sk in all_skills_dict.values()}
        attr_sk_options = [L["all_option"]] + [v for k, v in L["attr"].items() if k in skill_attrs] \
            + sorted(a for a in skill_attrs if a not in L["attr"])
        attr_sk_sel = st.selectbox(L["filter_attr"], attr_sk_options, key="sk_filter_attr")
        
    with sk_col5:
        cat_options = [
            L["cat_all"],
            L["cat_attack"],
            L["cat_penetrating"],
            L["cat_buff"],
            L["cat_debuff"],
            L["cat_status"],
            L["cat_heal"]
        ]
        cat_sel = st.selectbox(L["filter_category"], cat_options, key="sk_filter_category")

    # 필터링 로직 (digimon_core.filter_skills): 화면 라벨 -> 원본 값으로 변환
    inh_code = {L["inh_only"]: "inheritable", L["inh_all"]: "all", L["inh_sig"]: "signature"}[inh_sel]
    scope_code = {L["scope_aoe"]: "AoE", L["scope_single"]: "Single"}.get(scope_sel)
    attr_code = None if attr_sk_sel == L["all_option"] else {v: k for k, v in L["attr"].items()}.get(attr_sk_sel, attr_sk_sel)
    cat_code = {
        L["cat_attack"]: "Attack", L["cat_penetrating"]: "Penetrating", L["cat_buff"]: "Buff",
        L["cat_debuff"]: "Debuff", L["cat_status"]: "Status", L["cat_heal"]: "Heal"
    }.get(cat_sel)

    # 정렬: 계승 가능 스킬 우선 -> 이름순
    filtered_skills = filter_skills(all_skills_dict, search_sk_query, inh_code, scope_code, attr_code, cat_code)

    if not filtered_skills:
        st.warning(L["no_results"])
    else:
        st.markdown(f"<div style='font-size:0.75rem; color:#64748b; margin-bottom:8px;'>{L['search_results_count'].format(count=len(filtered_skills))}</div>", unsafe_allow_html=True)
        
        # 스킬 선택 셀렉트박스
        clean_keys = [s['clean_name'] for s in filtered_skills]
        if st.session_state.selected_skill_search not in clean_keys:
            st.session_state.selected_skill_search = clean_keys[0]
            
        cur_sk_idx = clean_keys.index(st.session_state.selected_skill_search)
        
        def format_skill_select(clean_k):
            sk = all_skills_dict.get(clean_k, {})
            inh_tag = "⭐ " if sk.get('inheritable') else "🔒 "
            sp_tag = f"SP {sk.get('sp', 0)}"
            return f"{inh_tag}{sk.get('name', clean_k)} [{sk.get('type')} • {sk.get('attr')} • {sp_tag}]"

        selected_clean_skill = st.selectbox(
            "SELECT SKILL",
            clean_keys,
            index=cur_sk_idx,
            format_func=format_skill_select,
            key=f"sk_search_sb_{search_sk_query}_{inh_sel}_{scope_sel}_{attr_sk_sel}_{cat_sel}"
        )
        st.session_state.selected_skill_search = selected_clean_skill
        sk = all_skills_dict.get(selected_clean_skill, {})
        
        # 선택된 스킬 상세 카드
        pwr_str = f"PWR {sk['power']}" if sk['power'] > 0 else "SUPPORT"
        sp_str = f"SP {sk['sp']}" if sk['sp'] > 0 else "SP 0"
        attr_elem = L['attr'].get(sk['attr'], sk['attr'])
        scope_badge = f"<span class='scope-badge-aoe'>⚡ {L['scope_aoe']}</span>" if sk['scope'] == 'AoE' else f"<span class='scope-badge-single'>🎯 {L['scope_single']}</span>"
        
        cat_badges = []
        for c in sk['categories']:
            c_label = c
            if c == 'Buff': c_label = '버프' if st.session_state.lang == 'KO' else 'Buff'
            elif c == 'Debuff': c_label = '디버프' if st.session_state.lang == 'KO' else 'Debuff'
            elif c == 'Status': c_label = '상태이상' if st.session_state.lang == 'KO' else 'Status'
            elif c == 'Heal': c_label = '회복/부활' if st.session_state.lang == 'KO' else 'Heal'
            elif c == 'Penetrating': c_label = '관통' if st.session_state.lang == 'KO' else 'Penetrating'
            elif c == 'Attack': c_label = '공격' if st.session_state.lang == 'KO' else 'Attack'
            cat_badges.append(f"<span class='cat-badge'>{c_label}</span>")
        cat_badges_html = " ".join(cat_badges)
        
        card_cls = "skill-card-inherit" if sk['inheritable'] else "skill-card-sig"
        inh_badge = f"<span class='skill-badge-lv'>{L['inherit_skill_badge']}</span>" if sk['inheritable'] else f"<span class='skill-badge-sig'>{L['sig_skill_badge']}</span>"
        
        st.markdown(f"""
        <div class="{card_cls}" style="padding:14px 16px; border-radius:10px; margin-bottom:18px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                <div>
                    <span style="font-size:1.25rem; font-weight:800; color:#ffffff;">{sk['name']}</span>
                    {inh_badge}
                    {scope_badge}
                    {cat_badges_html}
                </div>
                <div class="skill-props" style="font-size:0.8rem;">
                    <span>{sk['type']}</span> • <span>{attr_elem}</span> • <span>{pwr_str}</span> • <span>{sp_str}</span>
                </div>
            </div>
            <div style="font-size:0.85rem; color:#e2e8f0; margin-top:8px; line-height:1.5;">{sk['desc']}</div>
        </div>
        """, unsafe_allow_html=True)

        # 해당 스킬을 배우는 디지몬 목록 (Teachers & Learn Level)
        teachers = sk.get('teachers', [])
        st.markdown(f"<div style='font-family:Orbitron; font-size:0.95rem; font-weight:800; color:#38bdf8; letter-spacing:1px; margin-bottom:10px;'>{L['teachers_count_label'].format(count=len(teachers))}</div>", unsafe_allow_html=True)
        
        if not teachers:
            st.info(L["no_teachers"])
        else:
            # 습득 레벨 오름차순 정렬
            sorted_teachers = sorted(teachers, key=lambda x: (x['level'], x['digimon']))
            
            for t_idx, t in enumerate(sorted_teachers):
                t_mon = t['digimon']
                t_lv = t['level']
                t_name = KO_NAME_DICT.get(t_mon, t_mon) if st.session_state.lang == "KO" else t_mon
                t_sub = f"{t_mon}" if st.session_state.lang == "KO" and t_mon in KO_NAME_DICT else ""
                t_img = get_digimon_img_data(t_mon)
                t_stg = L["stage"].get(t['stage'], t['stage'])
                t_attr = L["attr"].get(t['attr'], t['attr'])
                t_mem = t['memory']
                
                t_stg_cls = get_stage_cls(t['stage'])
                t_attr_cls = get_attr_cls(t['attr'])
                
                lv_badge_html = f"<span class='learn-lv-badge'>Lv. {t_lv:02d}</span>"
                if OVERLAY:
                    # 좁은 창: 습득 레벨은 이름 줄에, 버튼은 아이콘만 (설명은 마우스를 올리면 표시)
                    t_col1, t_col3, t_col4 = st.columns([6, 1.1, 1.1], vertical_alignment="center")
                    t_col2 = None
                    view_label, target_label = "📖", "🎯"
                    name_lv_html = f" {lv_badge_html}"
                else:
                    t_col1, t_col2, t_col3, t_col4 = st.columns([5, 2, 2.2, 2.2], vertical_alignment="center")
                    view_label, target_label = L["btn_view_digimon"], L["btn_set_target"]
                    name_lv_html = ""
                
                with t_col1:
                    st.markdown(f"""
                    <div style="display:flex; align-items:center; gap:12px;">
                        <img src="{t_img}" style="width:42px; height:42px; border-radius:8px; background:#090e1c; border:1px solid rgba(56,189,248,0.3);" onerror="this.onerror=null;this.src='{fallback_svg}';">
                        <div>
                            <div style="font-size:0.92rem; font-weight:700; color:#ffffff;">{t_name} <span style="font-size:0.75rem; color:#94a3b8;">{t_sub}</span>{name_lv_html}</div>
                            <div style="display:flex; gap:4px; margin-top:2px;">
                                <span class="hud-badge {t_stg_cls}">{t_stg}</span>
                                <span class="hud-badge {t_attr_cls}">{t_attr}</span>
                                <span class="hud-badge" style="background:#090e1c; color:#94a3b8;">{t_mem} MEM</span>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                if t_col2 is not None:
                    with t_col2:
                        st.markdown(f"<div style='text-align:center;'>{lv_badge_html}</div>", unsafe_allow_html=True)
                    
                with t_col3:
                    if st.button(view_label, key=f"view_digi_{t_mon}_{t_idx}", help=L["btn_view_digimon"], on_click=set_guide_digimon, args=(t_mon,), use_container_width=True):
                        # 오버레이의 좁은 아이콘 칸 대신 화면 구석 알림으로 표시
                        (st.toast if OVERLAY else st.info)(L["msg_view_digi_info"].format(name=t_name, nav=L['nav_digimon_search']))
                        
                with t_col4:
                    t_routable = t_mon in digimon_list
                    if st.button(target_label, key=f"set_route_{t_mon}_{t_idx}", help=L["btn_set_target"] if t_routable else L["not_routable"], on_click=set_target_digimon, args=(t_mon,), disabled=not t_routable, use_container_width=True):
                        (st.toast if OVERLAY else st.success)(L["msg_set_target_success"].format(name=t_name, nav=L['nav_router']))
                        
                st.markdown("<div style='height:1px; background:rgba(56,189,248,0.1); margin:4px 0 10px 0;'></div>", unsafe_allow_html=True)