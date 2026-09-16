# ⚡ DIGIMON STORY: CYBER SLEUTH // Evolution Router & Field Guide

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**디지몬 스토리: 사이버 슬루스 / 해커스 메모리 (Digimon Story: Cyber Sleuth / Hacker's Memory)** 의 **최적 진화/퇴화 경로 계산기**, **공식 디지몬 도감**, 그리고 **스킬 계승 & 전수 탐색기**를 제공하는 웹 애플리케이션입니다.

EDENS/사이버펑크 HUD 스타일의 인터페이스로 구성되어 있으며, 다국어(한국어 / English) 및 다크 모드를 지원합니다.

---

## 🌟 주요 기능 (Key Features)

### 1. 🧬 최적 진화/퇴화 경로 탐색기 (Evolution Route Solver)
* **노력치 비용(Effort Cost) 기반 다익스트라(Dijkstra) 최단 경로 알고리즘**:
  * 단순 레벨업뿐만 아니라 퇴화(Devolution)를 활용한 최소 육성 비용으로 목표 디지몬에 도달하는 최적의 트리 계산.
  * 진화/퇴화 단계별 필요 레벨, HP/SP/ATK/DEF/INT/SPD 스탯 조건, ABI, 우정도(CAM), 진화 아이템 조건 완벽 표기.
* **실시간 경유 금지 (Dynamic BAN Filter)**:
  * 경로 도중 원치 않거나 아직 해금되지 않은 디지몬의 `[🚫 BAN]` 버튼을 누르면 실시간으로 해당 디지몬을 제외하고 대체 경로 즉시 재계산.
* **해커스 메모리(Hacker's Memory) 신규 디지몬 필터**:
  * 오리지널 사이버 슬루스 유저를 위한 HM 추가 디지몬 제외 옵션 제공.
* **스왑(Swap) 및 경로 내 디지몬 스킬 확인**:
  * 출발 디지몬 ↔ 목표 디지몬 원클릭 전환 및 경유 디지몬들의 고유기 / 계승 스킬 즉시 조회.

### 2. 📖 디지몬 공식 도감 (Digimon Field Guide / Encyclopedia)
* **공식 도감 번호순 정렬 (`#001` ~ `#341`)**:
  * 유년기부터 초궁극체까지 341종의 디지몬 전체 수록 (한글명 / 영문명 검색 지원).
* **상세 스펙 & 스탯 매트릭스**:
  * 세대, 속성, 메모리(Memory) 용량, 장비 슬롯(Equip Slots), 타입, 초기 스탯 및 LV 99 최종 스탯표.
* **양방향 진화 트리**:
  * 이전 단계(Devolution) 및 다음 단계(Evolution) 디지몬과 세부 진화 조건 목록.
* **진화 경로 탐색기 연동**:
  * 도감에서 원하는 디지몬을 `[출발 디지몬으로 설정]` 또는 `[목표 디지몬으로 설정]` 버튼으로 진화 계산기에 원클릭 등록.

### 3. 🔮 스킬 & 계승기 탐색기 (Skill & Inheritance Search)
* **다중 조건 정밀 필터링**:
  * **스킬명/효과 검색**: 키워드 기반 빠른 검색 (예: Acceleration Boost, 관통, 가속, 부활 등)
  * **공격 범위**: 전체(AoE) / 단일(Single)
  * **속성(Attribute)**: 불, 물, 식물, 전기, 바람, 땅, 빛, 어둠, 무속성
  * **효과 카테고리**: 관통(Penetrating), 상태이상(Status), 버프(Buff), 디버프(Debuff), 회복/부활(Heal), 고유기(Signature)
* **스킬 전수/경유 디지몬 목록**:
  * 해당 스킬을 습득할 수 있는 디지몬 목록과 요구 레벨(Learn Level) 제공.
  * 필수 버프(어셀러레이션 부스트 등)나 부활기, 관통기를 배울 수 있는 육성 경유 루트 설계 가능.

---

## 🎨 UI & 테마 (Design System)
* **Cyber Sleuth EDEN Terminal Theme**: 네온 시안 & 딥 다크 블루 기반의 HUD 인터페이스.
* **기기 독립적 고대비 다크 모드**: PC, 태블릿, 모바일 등 접속 기기의 라이트/다크 모드 설정과 무관하게 선명한 고대비 폰트 및 배경 유지.
* **다국어 지원**: 상단 사이드바를 통해 한국어(KO) 및 영어(EN) 실시간 전환 지원.

---

## 🚀 로컬 실행 방법 (How to Run Locally)

### 1. 저장소 클론 (Clone Repository)
```bash
git clone https://github.com/eyeonatK/DIGIMON-CYBER-SLEUTH-Evolution.git
cd DIGIMON-CYBER-SLEUTH-Evolution
```

### 2. 가상환경 구성 및 패키지 설치 (Install Dependencies)
```bash
# 가상환경 생성 (권장)
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 의존성 패키지 설치
pip install -r requirements.txt
```

### 3. 애플리케이션 실행 (Launch App)
```bash
streamlit run app.py
```
브라우저에서 `http://localhost:8501`로 접속합니다.

---

## 📁 프로젝트 구조 (Project Structure)

```text
DIGIMON-CYBER-SLEUTH-Evolution/
├── .streamlit/
│   └── config.toml             # 서버 전역 다크 테마 및 Streamlit 환경설정
├── assets/
│   └── portraits/              # 340+ 디지몬 로컬 초상화 이미지 캐시
├── app.py                      # 메인 Streamlit 애플리케이션 (UI, 라우팅, 도감, 스킬검색)
├── digimon_names_ko.json       # 영문-한글 디지몬 공식 명칭 매핑 데이터
├── locales.json                # UI 다국어(한국어/영어) 번역 사전
├── requirements.txt            # Python 의존성 목록
└── README.md                   # 프로젝트 문서
```

---

## 📊 데이터 출처 & 저작권 (Data Sources & Credits)

* **Data Sources**:
  * Kaggle: [Digimon Cyber Sleuth Complete Database](https://www.kaggle.com/datasets/lianebrisebois/digimon-cyber-sleuth-dataset)
  * DigiDB: [DigiDB.io](http://digidb.io/)
  * Grindosaur: [Grindosaur Digimon Database](https://www.grindosaur.com/en/games/digimon-story-cyber-sleuth)
* **Copyright**:
  * 본 프로젝트의 디지몬 캐릭터, 명칭 및 관련 지적 재산권은 **Bandai Namco Entertainment Inc.** 에 귀속됩니다.
  * 본 프로젝트는 팬 메이드 오픈소스 툴입니다.
