# Hermes Outbound Kit

**제품을 설명하면 국내외에서 잠재 고객을 찾고, 왜 지금 검토할 만한지 원문과 함께 보여 주는 영업 도구입니다.**

> “우리는 땅속 수도관에서 물이 새는 위치를 소리로 찾는 장비를 팔아. 국내에서 도입을 논의 중인 기관과 해외에서 이 장비를 유통할 회사를 찾아줘.”

에이전트가 제품을 누가 쓰고 누가 사는지 파악한 뒤, 조사할 국가와 자료를 고릅니다. 결과는 **지금 대응할 요청, 협력할 업체, 더 확인할 단서**로 나눠 검토합니다. 메일과 DM은 자동 발송하지 않습니다.

**[최신 ZIP 다운로드](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip)** · [내 제품으로 첫 조사](#first) · [Hermes 설치하기](docs/START.md) · [상황별 사용법](docs/MANUAL.md) · [기존 사용자 업데이트](docs/START.md#update)

![제품 설명 한 줄로 실행한 국내외 영업 조사 결과와 두 보고서 열기 버튼](docs/images/find-results.png)

## 처음이라면 보고서부터 열어 보세요

1. ZIP을 내려받아 압축을 풉니다.
2. `samples` 폴더에서 `public`을 열고 **`demo.html`**을 더블클릭합니다. 브라우저만 있으면 됩니다.
3. 가상 도시 해솔시가 민원 분류 시스템에 **2억 원을 요청**한 뒤 실제로 얼마를 확보했는지 아래로 내려가 보세요. 확정예산은 1억 5천만 원이고, 구매 공고에는 1억 4,500만 원이 표시됩니다.

![가상 공공영업 보고서에서 다음에 확인할 입찰 요건과 회의록 근거를 보여 주는 화면](docs/images/public-demo.png)

<a id="first"></a>
## 내 제품으로 국내와 해외를 한 번에 조사하기

아래 **A와 B 중 하나만** 따라 하세요. 두 방법 모두 인터넷과 [Python 3.11 이상](https://www.python.org/downloads/)이 필요합니다. 예시 보고서나 `sample_ready` 화면만 보였다면 아직 실제 조사를 시작하기 전입니다.

| 지금 상황 | 선택 |
|---|---|
| Codex, Claude Code 등 폴더에서 명령을 실행할 수 있는 AI를 이미 씁니다 | **A. 에이전트에서 조사하기** |
| 별도 AI 계정 없이 내 컴퓨터에서 실행하고 싶습니다 | **B. 내 컴퓨터에서 조사하기** |

### A. 에이전트에서 조사하기

압축을 푼 폴더를 에이전트에서 엽니다. `README.md`와 `outbound.py`가 함께 보이는지 확인하세요. 아래 요청에서 **제품 설명만 바꿔서** 붙여 넣습니다. Ollama나 별도 Hermes 설치는 생략해도 됩니다.

> 이 폴더의 `pack/skills/outbound/SKILL.md`와 `pack/skills/overseas-partner-research/SKILL.md`를 읽어 줘. **땅속 상수도관에서 물이 새는 위치를 소리로 찾는 누수 탐사 장비**를 팔아. 제품에 맞는 국가와 채널을 골라 국내와 해외 공개 자료를 실제로 조회해 줘. 원문을 열어 구매 요청, 유통·실증 후보, 기존 납품을 구분하고 마감된 건은 빼 줘. 검토한 결과를 `output/domestic.html`과 `output/overseas.html`에 저장하고 두 파일을 열어 줘. 연락은 하지 마.

이미 `setup.json`을 만들었다면 제품 설명 문장 대신 “이 폴더의 `setup.json`에서 제품과 고객을 읽어 줘”라고 쓰세요. 결과는 키트의 `output` 폴더에서 다시 열 수 있습니다.

### B. 내 컴퓨터에서 조사하기

**처음 한 번만 준비합니다.** Python은 키트를 실행하고, Ollama의 대화 모델은 제품을 이해하고 자료를 고릅니다. 이 과정에는 Hermes 설치나 API 키가 필요 없습니다.

1. [Python](https://www.python.org/downloads/)과 [Ollama](https://ollama.com/download)를 설치한 뒤 Ollama 앱을 엽니다. 이미 있다면 건너뜁니다.
2. Mac에서는 **터미널**, Windows에서는 **PowerShell**을 새로 엽니다. 아래 표의 첫 줄을 입력해 버전이 `3.11` 이상인지 확인하세요.
3. `ollama list`를 실행합니다. 설치된 로컬 대화 모델이 없다면 아래 마지막 줄로 [테스트에 사용한 모델](https://ollama.com/library/gemma4:e4b)을 받습니다. 약 9.5GB를 내려받으므로 여유 공간과 네트워크를 먼저 확인하세요. 다운로드가 끝날 때까지 기다립니다.

| 순서 | macOS | Windows |
|---|---|---|
| Python 확인 | `python3 --version` | `py -3 --version` |
| 설치된 모델 확인 | `ollama list` | `ollama list` |
| 모델이 없을 때만 | `ollama pull gemma4:e4b` | `ollama pull gemma4:e4b` |

**제품을 입력하고 실행합니다.** 키트 폴더에서 Mac은 **`Find.command`**, Windows는 **`Find.bat`**을 더블클릭합니다. `어떤 제품을 어디에 쓰나요?`가 보이면 아래처럼 한 줄로 입력하고 Enter를 누르세요.

> 땅속 상수도관에서 물이 새는 위치를 소리로 찾는 누수 탐사 장비를 국내 수도사업자에 공급하고 해외 유통·실증 파트너도 찾고 싶어.

**제품을 저장해 두고 싶다면** 먼저 `wizard.html`을 엽니다. 직군을 고르고 **내가 제안하는 제품·서비스**, **찾고 싶은 회사**를 수정합니다. 나머지는 기본값으로 두고 맨 아래 **setup.json 생성 및 다운로드**를 누릅니다. `setup.json`을 `outbound.py` 옆에 옮긴 뒤 `Find`를 실행하면 질문 없이 저장한 제품으로 조사합니다. 제품이 바뀌면 설정 파일만 바꾸세요. 설치를 반복할 필요가 없습니다.

**결과를 확인합니다.** 실행 창에 `[1/2] 국내`와 `[2/2] 해외`가 차례로 표시됩니다. 몇 분이 걸릴 수 있습니다. 끝나면 브라우저에서 두 보고서로 연결되는 요약 화면이 열립니다. 다시 보려면 `output`에서 가장 최근 날짜로 시작하는 폴더의 **`index.html`**을 엽니다. 한쪽 조회만 실패해도 성공한 쪽의 결과는 남습니다.

<details>
<summary>더블클릭이 차단되거나 결과가 열리지 않나요?</summary>

- **Mac**에서 터미널에 `cd`를 입력하고 스페이스바를 한 번 누릅니다. 압축을 푼 폴더를 터미널로 끌어놓고 Enter를 누른 뒤 `python3 outbound.py find`를 실행합니다. Linux도 키트 폴더에서 같은 명령을 씁니다.
- **Windows**에서 압축을 푼 폴더의 주소창에 `powershell`을 입력하고 Enter를 누른 뒤 `py -3 outbound.py find`를 실행합니다.
- **모델을 찾지 못한다면** Ollama가 실행 중인지, `ollama list`에 로컬 대화 모델이 있는지 확인합니다. 다운로드가 부담스럽다면 A를 이용하세요.
- **다른 제품이 검색되면** 실행 창의 제품명과 키트 폴더의 `setup.json`을 확인하세요. 설정 파일은 그대로 두고 한 번만 바꾸려면 `python3 outbound.py find --product "제품과 사용 현장"`을 실행합니다. Windows에서는 `python3` 대신 `py -3`을 씁니다.
- **후보가 0건이면** 상세 보고서의 조회 실패 안내와 검색어부터 봅니다. 제품명에 사용 현장이나 해결하는 문제를 덧붙여 다시 시도하세요.

</details>

### Hermes 채팅과 영업 관리를 함께 쓰고 싶다면

위 두 경로와 별도로 스킬, 연습용 영업 노트와 채팅도 설치할 수 있습니다. `wizard.html`에서 **연습 데이터**, **터미널 화면**, **나중에 연결 · 샘플 먼저**를 선택하고 `setup.json`을 키트 폴더에 둡니다. 그 폴더에서 아래 명령을 한 줄씩 실행하세요. Windows는 `python3`을 `py -3`으로 바꿉니다.

```sh
python3 outbound.py start --offline --no-launch
python3 outbound.py installer run --step engine --config setup.json
python3 outbound.py kit model
python3 outbound.py kit chat
```

Mac에서는 Git이 필요합니다. `git --version`을 실행했을 때 개발자 도구 설치 창이 나타나면 먼저 설치하세요. 첫 줄의 `sample_ready`는 **연습용 노트 생성**까지 성공했다는 뜻입니다. 두 번째 줄에서 Hermes를 내려받고, 세 번째 줄에서 모델과 인증 방법을 선택합니다. 마지막 줄에서 채팅이 열리면 위 A의 요청을 보냅니다. [자세한 설치와 업데이트 방법](docs/START.md)

## 어떤 자료를 볼까요?

| 원하는 일 | 키트가 찾는 자료 | 사용법 |
|---|---|---|
| 국내 고객 발굴 | 지방의회 회의록, 기관 공고, 공공SW 수요예보, 민간위탁 동의안, 투자 공시, 산업단지 입주 수요, 개인정보 처리방침 | [국내 조사](docs/RADAR.md) |
| 지자체 사업 검증 | 회의록에 나온 문제, 업무계획, 본예산과 추경, 나라장터 발주 조건 | [공공영업](docs/PUBLIC-SALES.md) |
| 해외 구매처와 파트너 발굴 | 제조 요청, 조달, 수입 기록, 연구·실증, 유통사, 구축사와 채용·전시 등 14개 경로 | [해외 조사](docs/WORLD.md) |
| 신규 소식 추적 | 채용, 투자, 발주계획, 사전규격, 입찰공고의 변화 | [시나리오별 실행](docs/WORKFLOWS.md) |
| 조사 이후 영업 관리 | 근거 대조, 메일·DM 초안 검수, 답장 분류, 수신 거부 관리, 일일 브리핑 | [상세 매뉴얼](docs/MANUAL.md) · [Obsidian](docs/OBSIDIAN.md) |

**예를 들어 화장품 용기를 수출한다면** 유럽 기업이 제조사를 직접 찾는 글부터 살펴봅니다. 아래 [체코 기업의 공개 요청](https://een.ec.europa.eu/partnering-opportunities/czech-family-owned-company-searching-producer-biopolymer-biodegradable-and)에는 가정 퇴비화 인증과 유분이 새지 않는 뚜껑 조건이 있습니다. 5천·1만 5천·3만 개는 각각 가격을 알려 달라는 수량입니다. 실제 발주량은 확인되지 않았습니다.

![체코 기업의 익명 제조 요청을 원문, 검토 의견, 다음 확인 사항으로 나눈 해외영업 보고서](docs/images/overseas-request.png)

## 비용과 준비물

- **예시 보고서**는 로그인이나 설치 없이 열립니다. 연습 실행과 기본 도구에는 Python 표준 라이브러리를 사용합니다.
- **제품별 자동 조사**에는 대화 에이전트 또는 로컬 모델을 활용합니다. 해외 공개 자료 수집에는 Clay·Apollo·LinkedIn·Apify 계정이 필요 없습니다. 모델과 선택 서비스에는 별도 요금이 생길 수 있습니다.
- **PDF 분석**에는 Poppler의 `pdftotext`가 필요합니다. **나라장터 실시간 API 감시**는 공공데이터포털 인증키가 필요합니다. [서비스별 준비물](docs/SERVICES.md)
- 공개 검색어는 검색 서비스와 원문 사이트로 전송됩니다. 공개할 수 있는 제품 설명만 입력하세요. API 키와 토큰은 `setup.json`이나 채팅에 넣지 마세요.
- 자료에 접근하지 못하거나 검색 범위에서 빠질 수 있습니다. 연락하기 전에는 공고의 정정·마감, 구매 주체와 자격을 원문에서 확인하세요.

[국내 자료별 사례](docs/SALES-SOURCES.md) · [해외 자료별 사례](docs/OVERSEAS-SIGNALS.md) · [스킬 목록](docs/SKILLS.md) · [서버 운영](docs/SERVER.md) · [라이선스](LICENSE)
