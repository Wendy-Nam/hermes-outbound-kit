# Hermes Outbound Kit

**제품을 한 문장으로 설명하면 AI가 국내외 잠재 고객을 찾고, 지금 연락할 만한 이유와 출처를 보여줍니다.** 메일과 DM은 초안까지만 작성합니다. 발송은 직접 합니다.

[최신 ZIP 받기](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip) · [첫 조사](#first) · [준비물](#ready) · [API 키](#keys) · [설치 안내](docs/START.md) · [기존 사용자 업데이트](#update) · [전체 사용법](docs/MANUAL.md)

![영업 5단계. 고객 정의, 국내 민간·국내 공공·해외 고객 발굴, 후보 검증, 제안 작성, 영업 관리](docs/images/outbound-guide.png)

<a id="ready"></a>

## 시작 전 준비물

- **결과만 미리 보기** · ZIP을 풀고 `samples/public/demo.html`을 여세요. 설치나 계정 없이 예시를 볼 수 있습니다.
- **내 제품으로 조사하기** · [Python 3.11 이상](https://www.python.org/downloads/), 인터넷, 폴더에서 명령을 실행할 수 있는 **Hermes·Claude Code·Codex 중 하나**가 필요합니다.

**기본 조사에는 별도 API 키나 로컬 모델이 필요 없습니다.** 사용 중인 AI의 요금과 이용 한도는 그대로 적용됩니다. 공개 가능한 제품 설명만 입력하세요.

<a id="first"></a>

## 내 제품으로 첫 조사하기

1. ZIP을 풀고 **Hermes, Claude Code 또는 Codex**에서 `outbound.py`가 있는 폴더를 엽니다.
2. 아래 예시에서 **제품과 찾고 싶은 고객**을 바꿔 채팅에 붙여 넣으세요.

   > AGENT-QUICKSTART.md를 읽고 지금 대화에서 조사해 줘. 땅속 수도관에서 물이 새는 곳을 소리로 찾는 장비를 팔아. 국내 탐사 업체는 채용 공고도 따로 찾아보고, 지자체는 장비 구매와 용역을 구분해 줘. 해외 유통사도 찾아서 후보별 원문과 확인할 점을 보여줘.

3. `output` 안의 새 폴더에서 `index.html`을 엽니다. 채용 공고처럼 따로 조사한 결과는 대화에서도 확인하세요.

<a id="keys"></a>

### 선택 기능별 준비물과 API 키

필요한 기능만 골라 준비하세요. [영업 5단계 보기](#features)

| 하고 싶은 일 | 필요한 것 |
|---|---|
| 공공데이터 렌즈로 자료 찾기 | API 키 없이 사용 |
| 업무계획서·예산서 PDF 읽기 | Poppler의 `pdftotext` |
| 이미지 공고·스캔 자료 읽기 | Tesseract와 한국어·영어 언어팩 |
| 나라장터 실시간 감시 | 공공데이터포털에서 [발주계획](https://www.data.go.kr/data/15129462/openapi.do)·[사전규격](https://www.data.go.kr/data/15129437/openapi.do)·[입찰공고](https://www.data.go.kr/data/15129394/openapi.do) 활용 신청 후 `DATA_GO_KR_API_KEY` 등록 |
| LinkedIn 담당자 찾기 | 검색식·보유 CSV는 키 없이 사용. [Apify](https://console.apify.com/settings/integrations)로 수집할 때만 `APIFY_TOKEN` |
| 미팅 녹음을 글로 바꾸기 | [Groq](https://console.groq.com/keys)의 `GROQ_API_KEY`. 회의 메모를 넣으면 키 없이 요약 가능 |
| 영업 보드로 보기 | [Obsidian](docs/OBSIDIAN.md) 설치. 노트 파일은 텍스트 편집기에서도 열 수 있음 |

<details>
<summary>API 키 등록 방법과 추가 도구 보기</summary>

[키트 폴더에서 터미널을 열고](docs/START.md#python-확인) 아래처럼 실행하세요. Windows에서는 `python3` 대신 `py -3`을 씁니다.

```sh
python3 outbound.py env set --key DATA_GO_KR_API_KEY
python3 outbound.py env status
```

첫 줄은 나라장터 예시입니다. 다른 서비스는 맨 끝을 표의 키 이름으로 바꾸세요. **실제 키 값은 터미널에 입력 안내가 뜰 때만 붙여 넣으세요.** 입력값은 화면에 보이지 않으며 내 컴퓨터의 `.env`에 저장됩니다. 채팅이나 `setup.json`에 넣지 마세요. 둘째 줄로 등록 여부를 확인합니다.

| 추가 기능 | 사용할 도구 또는 키 |
|---|---|
| 화면이 비어 보이는 웹페이지 읽기 | Crawl4AI·Playwright 또는 `FIRECRAWL_API_KEY` |
| 이미지 인식 대안 | `OPENAI_API_KEY` 또는 `OPENROUTER_API_KEY` |
| 대량 검수·채점 보조 | Jev의 `TYPESAFE_API_KEY` |
| 허용된 공개 사이트용 프록시 | `WEBSHARE_API_KEY` |
| 외부 앱 연결 | `COMPOSIO_CONSUMER_KEY` |

외부 서비스는 사용량에 따라 요금이 발생할 수 있습니다. [서비스별 상세 설정](docs/SERVICES.md)

</details>

<a id="features"></a>

## 5단계로 쓰는 법

첫 조사에서는 후보와 근거를 확인합니다. 제안 작성과 영업 관리는 필요한 단계만 따로 요청하세요.

<a id="profile"></a>

### 1. 고객 정의

| 준비할 자료 | AI가 정리하는 내용 |
|---|---|
| 제품 설명 한 문장 | 어떤 문제를 해결하고, 누가 쓰고 구매하는지 |
| 회사 소개서·홈페이지 | 목표 고객, 경쟁사와의 차이, 검색어 |
| 보낸 메일 예시 | 자주 쓰는 인사말, 문장 길이, 제안 방식 |

제품을 저장하려면 `wizard.html`에서 11개 직군 중 하나를 고르세요. 제품·지역·검색어·기본 CTA(상대에게 할 질문)를 확인하고 `setup.json`을 `outbound.py` 옆에 저장하세요.

<a id="discover"></a>

### 2. 고객 발굴

#### 국내 민간영업

| 자료 | 찾을 수 있는 단서 |
|---|---|
| 채용 공고·투자 뉴스 | 새로 맡길 업무와 투자금 사용 계획 |
| 투자설명서·산업단지 입주 수요조사 | 설비 투자와 공장 신설 계획 |
| 개인정보 처리방침 | 고객 상담이나 마케팅을 맡은 외부 업체의 변화 |
| 공공데이터 렌즈 | 지역과 업종별로 기업을 찾을 수 있는 공개 자료 |

#### 국내 공공영업

| 자료 | 확인할 질문 |
|---|---|
| 지방의회 회의록 | 왜 필요한가요? |
| 업무계획서·공공SW 수요예보·민간위탁 동의안 | 무엇을 언제 추진하고 누가 운영하나요? |
| 확정예산서·추경 | 요청한 금액 중 얼마가 편성됐나요? |
| 나라장터 발주계획·사전규격·입찰공고 | 언제, 어떤 조건으로 구매하나요? |

#### 해외영업

| 자료 | 찾을 수 있는 후보 |
|---|---|
| 유럽 기업 협력망(EEN)·공공조달 공고(TED) | 제조사나 공급사를 찾는 기업·기관 |
| 수입 기록·납품 사례·Shopify 파트너 목록 | 수입사, 유통사, 현지 구축사 |
| 연구·실증 과제·전시회·채용 공고 | 기술을 함께 시험하거나 사업을 확장하는 곳 |

[국내 조사](docs/RADAR.md) · [채용·투자 별도 조회](docs/WORKFLOWS.md) · [공공사업 대조](docs/PUBLIC-SALES.md) · [해외 14개 경로](docs/WORLD.md)

<a id="verify"></a>

### 3. 후보 검증

| 기능 | 확인할 내용 |
|---|---|
| 원문 대조 | 마감 여부, 실제 구매자, 기존 납품 여부 |
| 후보 비교 | 직접 판매할 기업과 유통 파트너의 우선순위 |
| 경쟁사·LinkedIn 조사 | 유사 기업과 담당자를 찾는 검색식 |

예를 들어 **누수 탐사 용역비**가 잡혔다면 장비를 준비하는 쪽이 지자체인지 용역 업체인지 먼저 확인하세요. 자동 검색에서 예산서가 빠질 수 있으니 금액은 원문과 대조하세요.

<a id="outreach"></a>

### 4. 제안 작성

| 기능 | 결과 |
|---|---|
| 첫 메일·LinkedIn DM | 회사별 근거와 내 말투를 반영할 수 있는 초안 |
| 해외 제안 | 영어·일본어·독일어·한국어 초안 |
| 후속 연락 | 2~4차 메시지와 표현·분량 점검 결과 |

해외 후보를 평가할 때는 AI에게 업체 목록을 CSV로 정리해 달라고 하세요. 일괄 초안에는 [별도 작성 양식](pack/skills/cold-outreach-draft/references/profiles/_template.json)이 필요합니다. **발송 전 이름, 번역, 제안 조건은 직접 확인하세요.**

<a id="manage"></a>

### 5. 영업 관리

| 기능 | 결과 |
|---|---|
| [Obsidian 영업 보드](docs/OBSIDIAN.md) | 회사별 연락 이력, 진행 단계, 오늘 할 일 |
| 답장 분석 | 11가지 유형, 긍정 회신율, 연락 금지 목록 |
| 미팅 준비·정리 | 사전 질문 3개, 메모나 녹음에서 뽑은 후속 업무와 메일 초안 |

답장을 분류한 뒤 영업 단계는 직접 변경하세요.

<details>
<summary>자주 쓰는 AI에 한 번만 연결하기</summary>

키트 폴더의 터미널에서 내 앱에 맞는 한 줄만 실행하세요. Windows에서는 `python3` 대신 `py -3`을 씁니다.

| 앱 | 연결 명령 | 새 대화에서 호출 |
|---|---|---|
| Hermes | `python3 outbound.py connect hermes` | `/hermes-outbound-kit` |
| Claude Code | `python3 outbound.py connect claude` | `/hermes-outbound-kit` |
| Codex | `python3 outbound.py connect codex` | `$hermes-outbound-kit` |

Mac은 `Find.command`, Windows는 `Find.bat`을 열어도 됩니다. [자세한 방법](docs/START.md#cli)

</details>

<a id="update"></a>

## 기존 사용자 업데이트

Windows에서는 `python3` 대신 `py -3`을 씁니다.

1. 새 ZIP을 **다른 폴더**에 풉니다. 기존 영업 노트는 그대로 두고 `setup.json`을 썼다면 사본만 옮깁니다.
2. Hermes 영업 스킬을 설치했다면 `python3 outbound.py update --dry-run`으로 변경 내역을 확인한 뒤 `python3 outbound.py update`를 실행합니다.
3. `connect`로 연결한 경우 새 폴더에서 같은 연결 명령을 다시 실행합니다.

[설치 경로와 업데이트 상세 안내](docs/START.md#update) · [라이선스](LICENSE)
