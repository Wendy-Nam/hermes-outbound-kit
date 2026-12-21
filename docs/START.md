# 처음 설치하고 내 제품으로 조사하기

[README](../README.md) · [상세 매뉴얼](MANUAL.md) · [기존 버전 업데이트](#update)

## 1. 내려받고 결과 미리 보기

[GitHub에서 최신 ZIP 받기](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip)를 누르고 압축을 **모두** 풉니다. `outbound.py`와 `wizard.html`이 나란히 보이는 곳이 키트 폴더입니다.

먼저 `samples/public/demo.html`을 더블클릭하세요. 파일이 브라우저에서 열리면 가상 도시의 민원 분류 시스템 사례가 보입니다. 맨 위에서 다음 행동을 보고 아래에서 회의록, 계획서, 확정예산서, 공고를 차례로 대조해 보세요. 이 예시에는 계정과 Python이 필요 없습니다.

## 2. 사용할 방법 고르기

**이미 사용하는 Hermes, Claude Code 또는 Codex가 있으면** 키트 폴더를 그 앱에서 열고 `AGENT-QUICKSTART.md`를 읽어 국내와 해외 영업기회를 조사해 달라고 요청하세요. 인터넷과 Python 3.11 이상이 필요합니다. 제품과 고객은 대화로 알려 주거나 기존 `setup.json`에서 읽도록 요청할 수 있습니다.

스킬을 다음에도 쓰려면 아래 명령 중 사용하는 에이전트에 맞는 한 줄을 실행하세요. Windows에서는 `python3` 대신 `py -3`을 사용합니다.

```sh
python3 outbound.py connect hermes
python3 outbound.py connect claude
python3 outbound.py connect codex
```

연결 후 새 채팅에서 Hermes·Claude Code는 `/hermes-outbound-kit`, Codex는 `$hermes-outbound-kit`을 선택합니다. 연결 위치를 미리 보려면 `--dry-run`을, 별도 설치 위치가 있으면 `--home` 뒤에 `skills` 폴더가 들어 있는 경로를 붙입니다. 앱에 스킬이 표시되지 않을 때는 키트 폴더를 열고 `AGENT-QUICKSTART.md`를 읽으라고 요청하면 됩니다.

Mac의 `Find.command` 또는 Windows의 `Find.bat`에서도 시작할 수 있습니다. 메뉴의 **기존 채팅**을 선택해 요청문을 복사하거나, 로그인한 Codex CLI 또는 Claude Code CLI를 선택해 실행합니다.

### Python 확인

**macOS**에서는 터미널을 열고 `cd `를 입력한 뒤 키트 폴더를 창에 끌어놓고 Enter를 누릅니다. `cd` 뒤에 공백이 한 칸 있어야 합니다. **Windows**에서는 압축을 푼 폴더를 열고 탐색기 주소창에 `powershell`을 입력한 뒤 Enter를 누릅니다.

| 확인할 내용 | macOS · Linux | Windows PowerShell |
|---|---|---|
| Python 3.11 이상 | `python3 --version` | `py -3 --version` |
| 키트 명령 목록 | `python3 outbound.py --help` | `py -3 outbound.py --help` |

Python이 없거나 버전이 낮으면 [Python 공식 다운로드](https://www.python.org/downloads/)에서 설치하고 터미널을 다시 엽니다. 아래 예시에서 Windows는 `python3`을 `py -3`으로 바꾸세요. 기본 명령에는 별도의 `pip install`이 필요 없습니다.

## 3. 새 Hermes 설치와 연습 실행

이미 사용하는 에이전트가 있으면 [4번](#ask)으로 이동합니다. 새 엔진이나 연습용 Obsidian 노트가 필요할 때 아래 절차를 사용하세요.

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

키트 폴더를 에이전트의 작업 폴더로 열고 `AGENT-QUICKSTART.md`를 읽도록 요청한 뒤 아래 예시 중 하나를 붙여 넣으세요. 제품과 사용 현장만 바꿔도 됩니다. 공개 가능한 용어를 사용하세요. 국내·해외 조사에서 검색어는 외부 사이트에 전달됩니다.

**국내 고객을 처음 찾는다면**

> `pack/skills/outbound/SKILL.md`를 읽고 조사해 줘. 공장에서 제품 표면의 흠집을 자동 검사하는 장비를 팔고 있어. 국내에서 생산라인을 늘릴 만한 회사를 찾아줘. 투자 계획과 이미 계약한 설비를 구분하고 원문과 다음 확인 사항을 HTML로 저장해 줘.

**지자체 사업이 실제 구매로 이어질지 궁금하다면**

> `pack/skills/korean-public-research/SKILL.md`를 읽고 춘천시 신북 반다비 체육센터 건립 사업을 조사해 줘. 회의록과 2026년 업무계획·본예산·추경을 대조하고, 관련 구매 공고가 있으면 품목과 마감도 확인해 줘. 확인하지 못한 항목은 따로 표시해 줘.

**해외 판매처를 찾는다면**

> `pack/skills/overseas-partner-research/SKILL.md`를 읽고 해외영업 기회를 찾아줘. 우리는 가정에서 퇴비화 가능한 PHA 화장품 용기를 소량 생산해. 국가와 자료는 직접 고르고, 제조사를 찾는 요청과 원료 공급 제안을 구분해 줘. 참여 조건과 마감을 확인하고 보고서를 HTML로 저장해 줘.

보고서에서 **어떤 이유로 후보를 남겼는지** 먼저 읽으세요. 그다음 원문을 열어 실제 구매 주체와 공급 조건, 정정·취소 여부를 확인합니다. 구매 의사가 확인되지 않은 수입 이력과 실증 과제는 협력 가능성을 조사할 때 활용합니다. 이메일과 DM은 자동으로 보내지 않습니다.

<a id="cli"></a>
## 5. 터미널에서 직접 실행하기

로그인한 Codex CLI 또는 Claude Code CLI로 국내와 해외를 한 번에 조사할 수 있습니다. 다음 중 하나를 실행하세요.

```sh
python3 outbound.py find --ai codex
python3 outbound.py find --ai claude
```

`setup.json`에 저장된 제품을 쓰거나 실행 중에 제품을 입력합니다. 한 번만 다른 제품을 조사하려면 `--product "제품과 사용 현장"`를 붙입니다. 별도로 저장한 결과 파일은 키트 폴더의 `output`에서 확인하세요.

저장한 제품을 자동으로 찾을 때는 키트 폴더의 `setup.json`, 설치된 `outbound-profile.json` 순으로 확인합니다. 다른 폴더의 설정은 `--config "기존 경로/setup.json"`으로 지정하세요. 설정과 설치 폴더의 `do-not-contact.txt`에 있는 제외 대상은 검색 결과를 걸러낼 때 사용합니다.

CLI 인증이 만료되면 해당 앱에서 다시 로그인하거나 현재 대화에서 [4번](#ask)을 이용하세요. 기존 자동 실행에 로컬 모델을 계속 쓰는 경우에만 `python3 outbound.py find --ai local`로 실행하세요.

연결한 AI 없이 다음과 같은 규칙 기반 국내 검색과 공공 예제를 실행할 수 있습니다. 공공사업 PDF 대조에는 Poppler의 `pdftotext`가 필요하며 나라장터 API 감시는 별도 인증키를 사용합니다.

```sh
python3 outbound.py public demo --html demo.html
python3 outbound.py radar --product "고객 상담 이력 통합 도구" --html domestic.html
python3 outbound.py public search 전산장비 --limit 5
python3 outbound.py public auto --agency 춘천시 --year 2026 --project "신북 반다비 체육센터 건립" --html budget.html
```

[국내 조사 범위](RADAR.md) · [예산과 공고 대조](PUBLIC-SALES.md) · [해외 14개 채널](WORLD.md) · [채용·투자 등 반복 수집](WORKFLOWS.md)

<a id="update"></a>
## 기존 버전 업데이트

1. **ZIP을 쓰는 경우** 새 ZIP을 다른 폴더에 풉니다. 기존 폴더를 보관하고 필요한 경우 `setup.json` 사본을 새 키트에 둡니다. Obsidian 볼트, 결과 기록과 인증 파일은 원래 위치에서 계속 사용합니다.
2. **Git을 쓰는 경우** 기존 수정 내용을 확인한 뒤 `main` 브랜치에서 `git pull --ff-only`로 키트 소스를 갱신합니다.
3. **기존 Hermes 영업 스킬도 갱신하는 경우** 새 키트에서 `python3 outbound.py update --dry-run`으로 확인한 뒤 `python3 outbound.py update`를 실행합니다. 기존 키트 설치 경로가 기본값과 다르면 두 명령에 `--home "설치 경로"`를 붙입니다. 직접 수정한 스킬과 고객 설정은 보존됩니다. 교체한 파일의 사본은 설치 폴더의 `.outbound-kit/backups`에 남습니다. 결과에 나온 업데이트 대상과 보존 파일을 확인하세요.
4. **에이전트에 연결했던 경우** 새 폴더에서 이전에 쓴 `connect hermes`, `connect claude` 또는 `connect codex` 명령을 다시 실행합니다. `--home`을 지정했다면 같은 경로를 사용하세요. 키트를 직접 읽는 방식은 새 폴더를 열면 됩니다.

## 자주 막히는 곳

| 화면에 보이는 증상 | 먼저 해 볼 일 |
|---|---|
| `outbound.py`를 찾을 수 없음 | 압축을 푼 뒤 `outbound.py`가 보이는 폴더에서 터미널을 다시 엽니다. |
| 질문이 다시 나오거나 설정을 못 읽음 | `setup.json`이 다운로드 폴더에 남아 있거나 `setup (1).json` 또는 `setup.json.txt`로 저장됐는지 확인합니다. |
| `기존 변경을 보존했습니다` | 이전 프로필이나 스킬과 내용이 다릅니다. 위의 업데이트 절차를 따릅니다. |
| `sample_ready`인데 채팅이 열리지 않음 | 3번의 실제 대화 연결을 진행합니다. `python3 outbound.py doctor`로 설치 상태를 확인할 수 있습니다. |
| 해외 조사 중 에이전트 연결 안내 | 기존 Hermes·Claude Code·Codex 채팅에서 [4번](#ask)을 진행합니다. |
| PDF나 검색 결과가 비어 있음 | `pdftotext -v`와 보고서의 조회 실패 안내를 확인합니다. 스캔 문서와 비공개 자료는 읽지 못할 수 있습니다. |

인증키나 비밀번호를 채팅, `setup.json` 또는 공개 저장소에 넣지 마세요. [서비스별 안전한 연결 방법](SERVICES.md)을 참고하세요.
