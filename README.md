# Hermes Outbound Kit

채용 공고, 투자 뉴스, 나라장터, LinkedIn과 해외 공개 자료에서 **내 제품을 살 고객과 함께 팔 파트너**를 찾습니다. 내 말투에 맞춘 메일 초안과 Obsidian 영업 보드까지 만들 수 있습니다. 발송은 직접 합니다.

**[최신 ZIP 받기](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip)** · [설치 안내](docs/START.md) · [기존 사용자 업데이트](#update) · [전체 사용법](docs/MANUAL.md)

<a id="first"></a>
## 내 제품으로 시작하기

### 에이전트에서 조사하기

1. ZIP을 풀고 **Hermes, Claude Code 또는 Codex**에서 `outbound.py`가 있는 폴더를 엽니다.
2. 아래 문장에서 **제품 설명만 바꿔서** 채팅에 붙여 넣으세요.

   > AGENT-QUICKSTART.md를 읽고 지금 대화에서 조사해 줘. 우리는 **땅속 수도관에서 물이 새는 위치를 소리로 찾는 장비**를 팔아. 국내 고객과 해외 유통 파트너를 찾아줘. 국가와 자료는 직접 고르고, 근거를 확인한 뒤 보고서를 열어 줘.

3. `output` 안의 새 폴더에서 **`index.html`**을 열면 국내와 해외 결과가 나옵니다. 후보마다 원문과 날짜를 확인하세요. 기존 납품 사례도 표시됩니다.

[Python 3.11 이상](https://www.python.org/downloads/), 인터넷, 폴더에서 명령을 실행할 수 있는 AI가 필요합니다. **Ollama나 새 모델을 설치할 필요가 없습니다.** 공개 가능한 제품 설명만 입력하세요. 선택한 AI의 이용 한도와 요금이 적용됩니다.

![국내와 해외 결과를 따로 열어 볼 수 있는 보고서 첫 화면](docs/images/find-results.png)

<details>
<summary>다음부터 짧은 명령으로 불러오려면</summary>

키트 폴더의 터미널에서 사용하는 앱에 맞는 **한 줄만** 실행하세요. Windows는 `python3` 대신 `py -3`을 씁니다.

| 앱 | 한 번만 실행 | 새 채팅에서 호출 |
|---|---|---|
| Hermes | `python3 outbound.py connect hermes` | `/hermes-outbound-kit` |
| Claude Code | `python3 outbound.py connect claude` | `/hermes-outbound-kit` |
| Codex | `python3 outbound.py connect codex` | `$hermes-outbound-kit` |

Mac의 `Find.command`나 Windows의 `Find.bat`을 열어도 됩니다. 1번은 기존 대화에 붙일 요청문을 만듭니다. 2번과 3번은 로그인된 Codex CLI 또는 Claude Code CLI로 바로 조사합니다. [자세한 실행 방법](docs/START.md#cli)

</details>

### 화면에서 내 영업 스타일 설정하기

`wizard.html`을 열고 직군과 제품을 입력하세요. 내려받은 `setup.json`을 `outbound.py` 옆에 두면 다음부터 **“저장된 제품으로 조사해 줘”**라고 하면 됩니다. [영업 노트 만들기와 Hermes 설치](docs/START.md)

## 이 키트로 할 수 있는 일

| 하고 싶은 일 | 사용법 |
|---|---|
| 브로셔로 제품 설정, 내 메일 말투 반영 | [영업 프로필](docs/MANUAL.md) |
| 채용·투자·LinkedIn에서 고객 찾기 | [영업 시나리오](docs/WORKFLOWS.md) |
| 회의록·업무계획·확정예산·나라장터 대조 | [공공영업](docs/PUBLIC-SALES.md) · [국내 조사](docs/RADAR.md) |
| 해외 구매처·대리점·구축 파트너 찾기 | [해외영업](docs/WORLD.md) |
| 초안 검수, 답장·수신 거부·미팅·영업 보드 관리 | [상세 사용법](docs/MANUAL.md) · [Obsidian](docs/OBSIDIAN.md) |

<a id="update"></a>
## 기존 사용자 업데이트

Windows에서는 `python3` 대신 `py -3`을 씁니다.

1. 새 ZIP은 **다른 폴더**에 풉니다. 예전 폴더와 영업 노트는 그대로 두세요. 기존 `setup.json`을 쓴다면 사본만 새 폴더에 넣으세요.
2. **예전에 Hermes 영업 스킬을 설치했다면** 새 폴더의 터미널에서 `python3 outbound.py update --dry-run`으로 대상과 변경 내역을 확인하고 `python3 outbound.py update`를 실행하세요. 수정한 스킬은 보존하고 교체할 파일은 백업합니다.
3. `connect`로 연결했다면 새 폴더에서 같은 명령을 한 번 더 실행하세요. 채팅에서 바로 쓴다면 새 폴더를 열면 됩니다.

[별도 설치 경로와 Git 업데이트](docs/START.md#update) · [기존 명령어 목록](https://github.com/Wendy-Nam/hermes-outbound-kit/blob/c3448ce3a7e0bd1569da3c8cb523da9d6a38186e/README.md) · [선택 서비스와 API 키](docs/SERVICES.md) · [라이선스](LICENSE)
