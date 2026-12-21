# 처음 설치하고 내 제품으로 조사하기

[README](../README.md) · [상세 매뉴얼](MANUAL.md) · [기존 버전 업데이트](#update)

## 1. 내려받고 결과 미리 보기

[GitHub에서 최신 ZIP 받기](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip)를 누르고 압축을 **모두** 풉니다. `outbound.py`와 `wizard.html`이 나란히 보이는 곳이 키트 폴더입니다.

먼저 `samples/public/demo.html`을 더블클릭하세요. 파일이 브라우저에서 열리면 가상 도시의 민원 분류 시스템 사례가 보입니다. 맨 위에서 다음 행동을 보고 아래에서 회의록, 계획서, 확정예산서, 공고를 차례로 대조해 보세요. 이 예시에는 계정과 Python이 필요 없습니다.

## 2. 사용할 방법 고르기

**국내·해외 보고서부터 만들려면** [README의 첫 조사](../README.md#first)를 따라 하세요. AI 에이전트를 사용하거나, 로컬 모델을 설치한 뒤 `Find.command` 또는 `Find.bat`을 열면 됩니다. `setup.json`이 있으면 입력한 제품을 사용하고, 없으면 실행 창에서 제품을 묻습니다. 새 제품이라면 설정 파일만 교체하세요. 3번의 Hermes 설치는 채팅과 영업 관리 기능을 함께 쓰려는 분을 위한 선택 단계입니다.

| 지금 상황 | 시작할 곳 |
|---|---|
| 파일을 읽고 명령을 실행하는 AI 에이전트가 이미 있어요 | Python 확인 후 [4번](#ask)으로 이동합니다. 에이전트에서 키트 폴더를 엽니다. |
| 영업용 Hermes를 새로 설치하고 싶어요 | Python을 확인하고 3번부터 진행합니다. |
| 터미널에서 필요한 기능만 실행할게요 | Python 확인 후 [5번](#cli)에서 명령을 고릅니다. |

### Python 확인

**macOS**에서는 터미널을 열고 `cd `를 입력한 뒤 키트 폴더를 창에 끌어놓고 Enter를 누릅니다. `cd` 뒤에 공백이 한 칸 있어야 합니다. **Windows**에서는 압축을 푼 폴더를 열고 탐색기 주소창에 `powershell`을 입력한 뒤 Enter를 누릅니다.

| 확인할 내용 | macOS · Linux | Windows PowerShell |
|---|---|---|
| Python 3.11 이상 | `python3 --version` | `py -3 --version` |
| 키트 명령 목록 | `python3 outbound.py --help` | `py -3 outbound.py --help` |

Python이 없거나 버전이 낮으면 [Python 공식 다운로드](https://www.python.org/downloads/)에서 설치하고 터미널을 다시 엽니다. 아래 예시에서 Windows는 `python3`을 `py -3`으로 바꾸세요. 기본 명령에는 별도의 `pip install`이 필요 없습니다.

## 3. 내 컴퓨터에 영업용 Hermes 설치하기

### 설정 만들기

1. 키트 폴더의 `wizard.html`을 브라우저로 엽니다. 가장 가까운 직군을 고른 뒤 제품과 찾고 싶은 회사를 **내 상황에 맞게 수정**합니다.
2. 첫 실행에서는 **연습 데이터**, **규칙 기반 템플릿**을 선택합니다. 추가 서비스, 메신저와 예약은 비워 둡니다.
3. 실행 대상은 **Desktop**, 설치 위치는 **이 기기의 터미널에서 실행**, 사용 화면은 **터미널 화면**으로 고릅니다. 인증 경로는 **나중에 연결 · 샘플 먼저**로 둡니다.
4. **setup.json 생성 및 다운로드**를 누릅니다. 다운로드한 `setup.json`을 키트 폴더로 옮깁니다. `setup.example.json`은 함께 제공되는 예제이므로 그대로 둡니다.

### 내 설정으로 연습하기

키트 폴더에서 차례대로 실행합니다.

```sh
python3 outbound.py validate --config setup.json
python3 outbound.py start --offline --no-launch
```

설정 검사에 통과하고 마지막에 **`sample_ready`**가 나오면 영업 스킬과 연습 결과가 준비됐습니다. 출력의 `vault`가 결과 폴더입니다. 기본 설정이라면 문서 폴더의 `Hermes-GTM`에서 `Dashboard.md`와 `GTM/Pipeline.md`를 확인합니다. 일반 텍스트 편집기로 읽거나 [Obsidian에서 열 수 있습니다](OBSIDIAN.md).

이 단계에서는 Hermes 엔진과 대화 모델 연결을 건너뜁니다. 연습 데이터에 나오는 회사와 초안은 실전 대상에서 제외하세요.

### 실제 대화 연결하기

앞 단계에서 선택한 터미널 방식으로 진행합니다. 첫 명령은 인터넷을 통해 필요한 엔진을 준비합니다. 첫 다운로드와 설치는 몇 분 이상 걸릴 수 있습니다. 두 번째 명령에서 모델과 인증 방법을 선택합니다. 모델에 따라 로그인이나 이용료가 필요할 수 있습니다.

```sh
python3 outbound.py installer run --step engine --config setup.json
python3 outbound.py kit model
python3 outbound.py kit chat
```

마지막 명령으로 채팅이 열리면 아래처럼 요청합니다. 다음부터는 같은 폴더에서 `python3 outbound.py kit chat`으로 시작합니다. 이 명령은 키트 전용 설치 경로를 사용합니다. 기존에 다른 곳에 설치한 Hermes는 평소 실행 방법을 사용하세요.

<a id="ask"></a>
## 4. 제품 설명으로 첫 조사 요청하기

키트 폴더를 에이전트의 작업 폴더로 열고 다음 예시 중 하나를 붙여 넣으세요. 제품과 사용 현장만 바꿔도 됩니다. 공개 가능한 용어를 사용하세요. 국내·해외 조사에서 검색어는 외부 사이트에 전달됩니다.

**국내 고객을 처음 찾는다면**

> `pack/skills/outbound/SKILL.md`를 읽고 조사해 줘. 공장에서 제품 표면의 흠집을 자동 검사하는 장비를 팔고 있어. 국내에서 생산라인을 늘릴 만한 회사를 찾아줘. 투자 계획과 이미 계약한 설비를 구분하고 원문과 다음 확인 사항을 HTML로 저장해 줘.

**지자체 사업이 실제 구매로 이어질지 궁금하다면**

> `pack/skills/korean-public-research/SKILL.md`를 읽고 춘천시 신북 반다비 체육센터 건립 사업을 조사해 줘. 회의록과 2026년 업무계획·본예산·추경을 대조하고, 관련 구매 공고가 있으면 품목과 마감도 확인해 줘. 확인하지 못한 항목은 따로 표시해 줘.

**해외 판매처를 찾는다면**

> `pack/skills/overseas-partner-research/SKILL.md`를 읽고 해외영업 기회를 찾아줘. 우리는 가정에서 퇴비화 가능한 PHA 화장품 용기를 소량 생산해. 국가와 자료는 직접 고르고, 제조사를 찾는 요청과 원료 공급 제안을 구분해 줘. 참여 조건과 마감을 확인하고 보고서를 HTML로 저장해 줘.

보고서에서 **어떤 이유로 후보를 남겼는지** 먼저 읽으세요. 그다음 원문을 열어 실제 구매 주체와 공급 조건, 정정·취소 여부를 확인합니다. 구매 의사가 확인되지 않은 수입 이력과 실증 과제는 협력 가능성을 조사할 때 활용합니다. 이메일과 DM은 자동으로 보내지 않습니다.

<a id="cli"></a>
## 5. 터미널에서 직접 실행하기

로컬 Ollama 대화 모델이 있으면 `python3 outbound.py find`로 국내와 해외를 한 번에 조사합니다. 키트 폴더의 `output` 아래에 실행별 폴더를 만들고 `index.html`을 엽니다. 별도 제품을 한 번만 조사하려면 `python3 outbound.py find --product "제품과 사용 현장"`을 쓰세요. 자동으로 브라우저를 열지 않으려면 `--no-open`을 붙입니다.

아래 명령은 각각 독립적으로 실행할 수 있습니다. `--html` 뒤의 파일을 키트 폴더에서 열면 됩니다. 같은 이름을 다시 쓰면 보고서가 갱신됩니다.

| 원하는 작업 | 필요한 것 |
|---|---|
| 가상 사례로 실행 확인 | Python |
| 국내 조사 | 인터넷. 기본 모드는 로컬 모델을 사용할 수 없으면 규칙으로 조사합니다. |
| 공공사업 대조 | 인터넷과 PDF를 읽는 Poppler의 `pdftotext`. 별도 나라장터 API 감시에는 인증키가 필요합니다. |
| 해외 조사 | 인터넷과 Ollama에 설치된 대화 모델. 위의 대화 에이전트 방식은 Ollama 없이 실행할 수 있습니다. |

```sh
# 연습 보고서를 직접 만들기
python3 outbound.py public demo --html demo.html

# 국내 고객 조사
python3 outbound.py radar --product "고객 상담 이력 통합 도구" --html domestic.html

# 회의록 검색 후 사업별 자료 대조
python3 outbound.py public search 전산장비 --limit 5
python3 outbound.py public auto --agency 춘천시 --year 2026 --project "신북 반다비 체육센터 건립" --html budget.html

# 설치된 로컬 대화 모델로 해외 조사
python3 outbound.py overseas discover --product "Shopify 주문과 재고를 ERP와 연결하는 앱" --html overseas.html
```

[국내 조사 범위](RADAR.md) · [예산과 공고 대조](PUBLIC-SALES.md) · [해외 14개 채널](WORLD.md) · [채용·투자 등 반복 수집](WORKFLOWS.md)

<a id="update"></a>
## 기존 버전 업데이트

- **ZIP 사용자**는 새 ZIP을 다른 폴더에 풉니다. 기존 `setup.json`, 개인 자료와 결과를 백업하고 새 폴더에 필요한 설정 파일만 복사합니다. 새 폴더에서 `python3 outbound.py validate --config setup.json`으로 확인합니다.
- **Git 사용자**는 `main` 브랜치에서 로컬 변경을 먼저 확인한 뒤 `git pull --ff-only`로 받습니다. 중단되면 작업 중인 변경을 먼저 보존하세요.
- **이미 설치된 스킬**과 저장소의 파일은 따로 관리됩니다. 변경된 파일은 설치기가 덮어쓰지 않습니다. 바로 쓰려면 새 키트 폴더를 열어 [4번](#ask)의 스킬을 직접 읽도록 요청하세요. 기존 스킬을 갱신할 때는 설치 폴더의 `skills`와 키트의 `pack/skills`를 비교해 직접 수정한 내용을 보존하세요.

기본 설치 폴더는 macOS·Linux에서 `~/.hermes-outbound`, Windows에서 `%LOCALAPPDATA%\hermes-outbound`입니다. 본인이 지정한 설치 위치가 있다면 그 폴더를 확인하세요.

## 자주 막히는 곳

| 화면에 보이는 증상 | 먼저 해 볼 일 |
|---|---|
| `outbound.py`를 찾을 수 없음 | 압축을 푼 뒤 `outbound.py`가 보이는 폴더에서 터미널을 다시 엽니다. |
| 질문이 다시 나오거나 설정을 못 읽음 | `setup.json`이 다운로드 폴더에 남아 있거나 `setup (1).json` 또는 `setup.json.txt`로 저장됐는지 확인합니다. |
| `기존 변경을 보존했습니다` | 이전 프로필이나 스킬과 내용이 다릅니다. 위의 업데이트 절차를 따릅니다. |
| `sample_ready`인데 채팅이 열리지 않음 | 3번의 실제 대화 연결을 진행합니다. `python3 outbound.py doctor`로 설치 상태를 확인할 수 있습니다. |
| 해외 조사에서 로컬 모델 오류 | 대화 에이전트로 4번을 진행하거나 `ollama list`에서 설치된 대화 모델을 확인합니다. |
| PDF나 검색 결과가 비어 있음 | `pdftotext -v`와 보고서의 조회 실패 안내를 확인합니다. 스캔 문서와 비공개 자료는 읽지 못할 수 있습니다. |

인증키나 비밀번호를 채팅, `setup.json` 또는 공개 저장소에 넣지 마세요. [서비스별 안전한 연결 방법](SERVICES.md)을 참고하세요.
