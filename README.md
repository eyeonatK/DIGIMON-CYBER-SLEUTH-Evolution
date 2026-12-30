# ⚡ DIGIMON STORY: CYBER SLEUTH // Evolution Router & Field Guide

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**디지몬 스토리: 사이버 슬루스 / 해커스 메모리 (Digimon Story: Cyber Sleuth / Hacker's Memory)** 의 **최적 진화/퇴화 경로 계산기**, **공식 디지몬 도감**, 그리고 **스킬 계승 & 전수 탐색기**를 제공하는 웹 애플리케이션입니다.

EDENS/사이버펑크 HUD 스타일의 인터페이스로 구성되어 있으며, 다국어(한국어 / English) 및 다크 모드를 지원합니다.

---

## 🌟 주요 기능 (Key Features)

### 1. 🧬 최적 진화/퇴화 경로 탐색기 (Evolution Route Solver)
* **요구 레벨 합 기반 다익스트라(Dijkstra) 최단 경로 알고리즘**:
  * 진화 1회의 비용 = 진화할 디지몬의 요구 레벨(조건이 없으면 단계별 기본 레벨), 퇴화 1회의 비용 = 1로 두고, 퇴화(Devolution)를 섞어 총 비용이 가장 적은 경로를 계산.
  * 진화/퇴화 단계별 필요 레벨, HP/SP/ATK/DEF/INT/SPD 스탯 조건, ABI, 우정도(CAM), 진화 아이템 조건 완벽 표기.
* **실시간 경유 금지 (Dynamic BAN Filter)**:
  * 경로의 퇴화 단계 옆 `[차단 / BAN]` 버튼을 누르면 해당 디지몬을 거치지 않는 대체 경로를 즉시 재계산. 차단 목록은 사이드바(오버레이에서는 ⚙ 설정)에서 해제.
* **해커스 메모리(Hacker's Memory) 신규 디지몬 필터**:
  * 오리지널 사이버 슬루스 유저를 위한 HM 추가 디지몬 제외 옵션 제공.
* **스왑(Swap) 및 경로 내 디지몬 스킬 확인**:
  * 출발 디지몬 ↔ 목표 디지몬 원클릭 전환 및 경유 디지몬들의 고유기 / 계승 스킬 즉시 조회.
* **경로 고정 & 진행 체크리스트 (Pinned Route)**:
  * `[📌 이 경로 고정]`을 누르면 경로 탭 맨 위에 단계별 체크리스트, 진행률, "다음 단계"와 그 진화 조건이 표시됩니다. 게임에서 한 단계씩 진행하며 체크하세요.
  * 체크 상태는 브라우저 탭(세션)이 열려 있는 동안 유지됩니다. 앱을 다시 시작하면 초기화됩니다.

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

### 4. 🎮 인게임 오버레이 (In-Game Overlay)
게임을 하면서 화면 한쪽에 띄워 두고 보는 **항상 위(Always-on-top) 작은 창**입니다.

* `overlay.py`가 앱을 내 PC 안(127.0.0.1)에서 실행하고, 좁은 창에 맞춘 **오버레이 화면(`?overlay=1`)** 을 엽니다. 창을 닫으면 앱도 함께 종료됩니다.
* 창 위치·크기·투명도는 `~/.cybersleuth_overlay.json`에 저장되어 다음 실행 때 복원됩니다. 저장된 위치의 모니터가 없어졌다면 기본 위치로 열고, 창이 화면보다 크면 화면에 맞게 줄여서 엽니다.
* 앱(Streamlit) 로그는 임시 폴더의 `cybersleuth_overlay_streamlit.log`에 남습니다. 실행에 실패하면 로그 끝부분이 터미널에 표시됩니다.
* **전역 단축키 (Windows)** — 게임 중에도 동작하며, `--hotkey-*` 옵션으로 바꿀 수 있습니다.

  | 단축키 | 동작 |
  |---|---|
  | `Ctrl+Shift+D` | 오버레이 보이기 / 숨기기 (다시 보일 때 게임의 포커스를 빼앗지 않음) |
  | `Ctrl+Shift+↑` / `Ctrl+Shift+↓` | 더 불투명하게 / 더 투명하게 (30% ~ 100%) |
  | `Ctrl+Shift+T` | 클릭 통과 켜기/끄기 — 켜면 마우스 클릭이 오버레이를 지나 게임으로 전달됨 |

* **게임 화면 모드**: 게임을 **창 모드** 또는 **테두리 없는 창 모드**로 실행해야 오버레이가 게임 위에 보입니다. *전체 화면(독점) 모드*에서는 어떤 오버레이 창도 게임에 가려집니다.
* **Windows가 아닌 OS**: 항상 위 창은 동작하지만 전역 단축키·투명도는 지원하지 않습니다.
* **콘솔(Switch/PS4 등)·두 번째 화면**: 오버레이 없이 일반 웹 화면을 휴대폰·태블릿·다른 모니터에서 열어 사용하세요. 브라우저에서 `?overlay=1`을 붙이면 좁은 화면용 배치로 볼 수 있습니다.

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

### 4. 인게임 오버레이 실행 (Windows 권장)
```bash
pip install -r requirements.txt -r requirements-overlay.txt   # pywebview 추가 설치
python overlay.py
```
* Windows 10/11에는 필요한 Edge WebView2 런타임이 보통 이미 설치되어 있습니다.
* 주요 옵션: `--width 440 --height 860`, `--opacity 0.9`, `--no-hotkeys`, `--no-on-top`, `--reset`(저장된 위치·크기·투명도를 기본값으로), `--url http://127.0.0.1:8501`(이미 실행 중인 앱에 연결). 전체 목록은 `python overlay.py --help`.
* 단축키가 다른 프로그램과 겹치면 해당 단축키만 건너뛰고 터미널에 알려 줍니다. 예: `--hotkey-toggle ctrl+alt+o`

### 5. 테스트 실행
```bash
python -m unittest discover -s tests
```
* Pull Request와 `main` push 때 GitHub Actions(`.github/workflows/tests.yml`)가 같은 테스트를 Windows·Linux, Python 3.10·3.12에서 실행합니다. 테스트에는 pywebview가 필요 없습니다.

---

## 📁 프로젝트 구조 (Project Structure)

```text
DIGIMON-CYBER-SLEUTH-Evolution/
├── .github/workflows/tests.yml # CI: Windows·Linux × Python 3.10·3.12 테스트
├── .streamlit/
│   └── config.toml             # 서버 전역 다크 테마 및 Streamlit 환경설정
├── assets/
│   └── portraits/              # 340+ 디지몬 로컬 초상화 이미지 캐시
├── tests/                      # unittest 테스트 (로직, 앱 실행, 오버레이 실행기)
├── app.py                      # 메인 Streamlit 애플리케이션 (UI: 경로 탐색, 도감, 스킬검색, 오버레이 배치)
├── digimon_core.py             # 데이터 로딩·경로 탐색·스킬 필터 로직 (Streamlit 없이 동작)
├── overlay.py                  # 인게임 오버레이 실행기 (pywebview, 단축키)
├── *.xls                       # 게임 데이터 (확장자는 xls지만 내용은 세미콜론 구분 CSV)
├── digimon_names_ko.json       # 영문-한글 디지몬 공식 명칭 매핑 데이터
├── locales.json                # UI 다국어(한국어/영어) 번역 사전
├── requirements.txt            # Python 의존성 목록
├── requirements-overlay.txt    # 오버레이 창용 추가 의존성 (pywebview)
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
