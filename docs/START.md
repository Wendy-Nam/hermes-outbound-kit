# 처음 설치하고 내 제품으로 조사하기

[프로젝트 소개](../README.md) · [사용 가이드 목차](README.md) · [기존 사용자 업데이트](#update) · [상세 매뉴얼](MANUAL.md)

<a id="ask"></a>

## 1. 쓰고 있는 AI로 첫 조사하기

**준비물은 Python 3.11 이상, 인터넷, 작업 폴더를 열고 명령을 실행할 수 있는 Hermes·Claude Code·Codex 중 하나입니다.** 기본 조사에는 별도 API 키나 로컬 모델이 필요 없습니다. [Python 확인 방법](#python-확인) · [선택 기능별 준비물](SERVICES.md)

1. [최신 ZIP 받기](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip)를 눌러 압축을 모두 풉니다. `outbound.py`와 `wizard.html`이 보이는 곳이 키트 폴더입니다.
2. 평소 쓰는 AI에서 작업 폴더를 선택할 때 압축을 푼 키트 폴더를 고릅니다. 아래 예시에서 **제품과 고객**을 바꿔 채팅에 붙여 넣으세요.

   > AGENT-QUICKSTART.md를 읽고 내 제품으로 영업기회를 찾아줘. 땅속 수도관에서 물이 새는 곳을 소리로 찾는 장비를 팔아. 국내 탐사 업체는 채용 공고도 찾아보고, 지자체 사업은 장비 구매와 용역을 구분해 줘. 해외 유통사도 찾아서 후보마다 원문, 지금 확인할 이유, 아직 모르는 점을 적어줘.

3. 조사 후 AI가 알려 주는 `output/…/index.html`을 엽니다. 국내·해외 상세 보고서에서 **후보를 남긴 이유와 원문**을 확인하세요. 별도 채용 조회나 공공 문서 대조는 채팅에도 나올 수 있습니다.

‘누수 탐사 용역’ 예산이 보이면 장비를 지자체가 살지, 용역 업체가 준비할지 발주 조건에서 확인하세요. 조회가 실패한 자료는 미확인으로 둡니다. 조사에 쓰는 제품 설명과 검색어는 공개 가능한 범위에서 작성하세요.

**결과 화면만 보고 싶다면** ZIP 안의 `samples/public/demo.html`을 브라우저에서 여세요. 가상 도시 사례에서 회의록, 계획서, 확정예산서, 공고를 차례로 볼 수 있습니다. 계정이나 Python은 필요 없습니다.

<details>
<summary>국내 민간·공공·해외 조사 요청문 더 보기</summary>

**국내 고객을 처음 찾는다면**

> `pack/skills/outbound/SKILL.md`를 읽고 조사해 줘. 공장에서 제품 표면의 흠집을 자동 검사하는 장비를 팔고 있어. 국내에서 생산라인을 늘릴 만한 회사를 찾아줘. 투자 계획과 이미 계약한 설비를 구분하고 원문과 다음 확인 사항을 HTML로 저장해 줘.

**지자체 사업이 실제 구매로 이어질지 궁금하다면**

> `pack/skills/korean-public-research/SKILL.md`를 읽고 춘천시 신북 반다비 체육센터 건립 사업을 조사해 줘. 회의록과 2026년 업무계획·본예산·추경을 대조하고, 관련 구매 공고가 있으면 품목과 마감도 확인해 줘. 확인하지 못한 항목은 따로 표시해 줘.

**해외 판매처를 찾는다면**

> `pack/skills/overseas-partner-research/SKILL.md`를 읽고 해외영업 기회를 찾아줘. 우리는 가정에서 퇴비화 가능한 PHA 화장품 용기를 소량 생산해. 국가와 자료는 직접 고르고, 제조사를 찾는 요청과 원료 공급 제안을 구분해 줘. 참여 조건과 마감을 확인하고 보고서를 HTML로 저장해 줘.

</details>

## 2. Python 확인과 AI 연결

### Python 확인

- **macOS** · 터미널에서 `cd`와 공백 한 칸을 입력한 뒤 키트 폴더를 창에 끌어놓고 Enter를 누릅니다.
- **Windows** · 키트 폴더를 연 후 탐색기 주소창에 `powershell`을 입력하고 Enter를 누릅니다.

| 확인할 내용 | macOS · Linux | Windows PowerShell |
|---|---|---|
| Python 3.11 이상 | `python3 --version` | `py -3 --version` |
| 키트 명령 목록 | `python3 outbound.py --help` | `py -3 outbound.py --help` |

Python이 없거나 버전이 낮으면 설치한 뒤 터미널을 다시 엽니다. 기본 명령에는 별도의 `pip install`이 필요 없습니다. [Python 공식 다운로드](https://www.python.org/downloads/)

<details>
<summary>즐겨 쓰는 AI에서 이름으로 바로 호출하기</summary>

항상 같은 키트를 쓰려면 키트 폴더의 터미널에서 **내 앱에 해당하는 한 줄**을 실행하세요. Windows에서는 `python3` 대신 `py -3`을 씁니다.

| 앱 | 연결 명령 | 새 채팅에서 선택 |
|---|---|---|
| Hermes | `python3 outbound.py connect hermes` | `/hermes-outbound-kit` |
| Claude Code | `python3 outbound.py connect claude` | `/hermes-outbound-kit` |
| Codex | `python3 outbound.py connect codex` | `$hermes-outbound-kit` |

연결 위치를 미리 보려면 명령에 `--dry-run`을 붙이세요. 별도 설치 위치를 쓰면 `--home` 뒤에 `skills` 폴더가 들어 있는 경로를 붙입니다. 목록에서 키트가 보이지 않으면 새 채팅에서 작업 폴더를 열고 [첫 조사 요청문](#ask)을 사용하세요.

</details>

<a id="hermes-install"></a>

## 3. 새 Hermes 설치와 연습 실행

새로 Hermes를 설치하거나 내 설정으로 연습할 때 사용하세요.

<details>
<summary>설정 만들기, 연습 실행, 실제 대화 연결</summary>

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

마지막 명령으로 채팅을 열고 [첫 조사 요청문](#ask)을 사용하세요. 다음부터는 같은 폴더에서 `python3 outbound.py kit chat`으로 시작합니다. 이 명령은 키트 전용 설치 경로를 사용합니다. 기존에 다른 곳에 설치한 Hermes는 평소 실행 방법을 사용하세요.

</details>

<a id="cli"></a>

## 4. 터미널에서 직접 실행하기

Mac의 `Find.command` 또는 Windows의 `Find.bat`을 더블클릭하면 시작 메뉴가 열립니다. **1. 열린 AI 대화에 붙여 넣기**를 선택해 요청문을 복사하세요. 로그인한 Codex CLI 또는 Claude Code CLI로 실행할 수도 있습니다. Windows에서는 아래 명령의 `python3` 대신 `py -3`을 씁니다.

<details>
<summary>조사 명령과 기존 제품 설정 사용 방법</summary>

로그인한 Codex CLI 또는 Claude Code CLI로 국내와 해외를 한 번에 조사할 수 있습니다. 다음 중 하나를 실행하세요.

```sh
python3 outbound.py find --ai codex
python3 outbound.py find --ai claude
```

`setup.json`에 저장된 제품을 쓰거나 실행 중에 제품을 입력합니다. 한 번만 다른 제품을 조사하려면 `--product "제품과 사용 현장"`를 붙입니다. 별도로 저장한 결과 파일은 키트 폴더의 `output`에서 확인하세요.

저장한 제품을 자동으로 찾을 때는 키트 폴더의 `setup.json`, 설치된 `outbound-profile.json` 순으로 확인합니다. 다른 폴더의 설정은 `--config "기존 경로/setup.json"`으로 지정하세요. 설정과 설치 폴더의 `do-not-contact.txt`에 있는 제외 대상은 검색 결과를 걸러낼 때 사용합니다.

CLI 인증이 만료되면 해당 앱에서 다시 로그인하거나 현재 대화에서 [첫 조사](#ask)를 진행하세요. 기존 자동 실행에 로컬 모델을 계속 쓰는 경우에만 `python3 outbound.py find --ai local`로 실행하세요.

연결한 AI 없이 다음과 같은 규칙 기반 국내 검색과 공공 예제를 실행할 수 있습니다. 공공사업 PDF 대조에는 Poppler의 `pdftotext`가 필요하며 나라장터 API 감시는 별도 인증키를 사용합니다.

```sh
python3 outbound.py public demo --html demo.html
python3 outbound.py radar --product "고객 상담 이력 통합 도구" --html domestic.html
python3 outbound.py public search 전산장비 --limit 5
python3 outbound.py public auto --agency 춘천시 --year 2026 --project "신북 반다비 체육센터 건립" --html budget.html
```

[국내 조사 범위](RADAR.md) · [예산과 공고 대조](PUBLIC-SALES.md) · [해외 14개 채널](WORLD.md) · [채용·투자 등 반복 수집](WORKFLOWS.md)

</details>

<a id="update"></a>

## 기존 버전 업데이트

1. **ZIP으로 받은 경우** 새 ZIP을 다른 폴더에 풉니다. 기존 폴더를 보관하고 필요하면 `setup.json` 사본만 새 키트에 둡니다. Obsidian 볼트, 결과 기록, 인증 파일은 원래 위치에서 그대로 사용합니다.
2. **Git으로 받은 경우** 기존 수정 내용을 확인하고 `main` 브랜치에서 `git pull --ff-only`로 갱신합니다.
3. **기존 Hermes 영업 스킬을 갱신하는 경우** 새 키트에서 아래 명령을 차례대로 실행합니다. 첫 줄의 결과에서 업데이트 대상과 보존 파일을 확인한 뒤 두 번째 줄을 실행하세요.

   ```sh
   python3 outbound.py update --dry-run
   python3 outbound.py update
   ```

   Windows에서는 `python3` 대신 `py -3`을 씁니다. 별도 설치 경로를 쓰면 두 줄에 `--home "설치 경로"`를 붙입니다. 직접 수정한 스킬과 고객 설정은 보존됩니다. 교체한 파일의 사본은 설치 폴더의 `.outbound-kit/backups`에 남습니다.

4. **AI 앱에 키트를 연결했던 경우** 새 폴더에서 이전에 쓴 `connect hermes`, `connect claude` 또는 `connect codex` 명령을 다시 실행합니다. `--home`을 지정했다면 같은 경로를 쓰세요. 채팅에서 키트를 직접 읽는 방식은 새 폴더를 열면 됩니다.

## 자주 막히는 곳

| 화면에 보이는 증상 | 먼저 해 볼 일 |
|---|---|
| `outbound.py`를 찾을 수 없음 | 압축을 푼 뒤 `outbound.py`가 보이는 폴더에서 터미널을 다시 엽니다. |
| 질문이 다시 나오거나 설정을 못 읽음 | `setup.json`이 다운로드 폴더에 남아 있거나 `setup (1).json` 또는 `setup.json.txt`로 저장됐는지 확인합니다. |
| `기존 변경을 보존했습니다` | 이전 프로필이나 스킬과 내용이 다릅니다. 위의 업데이트 절차를 따릅니다. |
| `sample_ready`인데 채팅이 열리지 않음 | [새 Hermes 설치의 실제 대화 연결](#hermes-install)을 진행합니다. `python3 outbound.py doctor`로 설치 상태를 확인할 수 있습니다. |
| 해외 조사 중 에이전트 연결 안내 | 기존 Hermes·Claude Code·Codex 채팅에서 [첫 조사](#ask)를 진행합니다. |
| PDF나 검색 결과가 비어 있음 | `pdftotext -v`와 보고서의 조회 실패 안내를 확인합니다. 스캔 문서와 비공개 자료는 읽지 못할 수 있습니다. |

인증키와 비밀번호는 내 컴퓨터에만 보관하세요. [서비스별 키 등록 안내](SERVICES.md)
