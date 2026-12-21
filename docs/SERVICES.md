# 어떤 기능에 API 키가 필요한가요?

**기본 조사에는 별도 API 키가 필요 없습니다.** API 키는 키트가 외부 서비스를 쓸 때 필요한 비밀번호입니다. 아래에서 쓸 기능만 골라 준비하세요. 서비스에 따라 요금이나 사용량 제한이 있습니다.

| 하고 싶은 일 | 준비할 것 |
|---|---|
| 공공데이터 렌즈에서 업체 목록 찾기 | 공개 자료는 키 없이 검색합니다. |
| 업무계획서와 예산서 PDF 읽기 | PDF에서 글자를 읽는 Poppler의 `pdftotext` |
| 이미지로 올라온 채용 공고나 스캔 문서 읽기 | 글자 인식 도구 Tesseract와 한국어·영어 언어팩 |
| 나라장터 신규·변경 공고 확인하기 | 공공데이터포털에서 필요한 항목을 골라 이용 신청을 하세요. [발주계획](https://www.data.go.kr/data/15129462/openapi.do) · [사전규격](https://www.data.go.kr/data/15129437/openapi.do) · [입찰공고](https://www.data.go.kr/data/15129394/openapi.do)<br>키 이름은 `DATA_GO_KR_API_KEY`입니다. |
| LinkedIn에서 담당자 찾기 | 검색어를 만들거나 기존 CSV 파일을 읽을 때는 키가 필요 없습니다. Apify로 수집할 때만 [Apify 설정](https://console.apify.com/settings/integrations)에서 `APIFY_TOKEN`을 받으세요. |
| 미팅 녹음을 글로 옮기기 | [Groq에서 발급받은 키](https://console.groq.com/keys)를 `GROQ_API_KEY`로 등록하세요. 직접 쓴 메모는 키 없이 정리합니다. |
| 영업 보드 보기 | Obsidian을 쓰세요. 노트만 읽으려면 메모장으로도 충분합니다. |

<a id="keys"></a>

## 발급받은 키 등록하기

아래는 나라장터 예시입니다. 다른 서비스는 `DATA_GO_KR_API_KEY` 대신 표에 적힌 키 이름을 쓰세요. 발급받은 값은 2단계에서만 붙여 넣으세요. 명령어, 채팅, `setup.json`, GitHub에 남기지 마세요.

1. `outbound.py`가 있는 폴더에서 터미널을 여세요. Windows에서는 `python3` 대신 `py -3`을 쓰세요.
2. `python3 outbound.py env set --key DATA_GO_KR_API_KEY`를 실행하세요. 키를 입력하라는 안내가 나오면 값을 붙여 넣고 Enter를 누르세요. 화면에 글자가 보이지 않아도 정상입니다.
3. `python3 outbound.py env status`를 실행하세요. `설정됨(.env)`은 파일에서, `설정됨(process_env)`는 환경 변수에서 키를 읽었다는 뜻입니다. 해당 기능을 실행해 실제로 연결되는지도 확인하세요.

키를 지우려면 `python3 outbound.py env unset --key APIFY_TOKEN`에서 `APIFY_TOKEN`을 지울 키 이름으로 바꾸세요.

기본 저장 위치는 macOS·Linux에서 `~/.hermes-outbound/.env`, Windows에서 `%LOCALAPPDATA%\hermes-outbound\.env`입니다. 설치 폴더를 따로 정했다면 등록, 확인, 삭제 명령에 모두 같은 `--home "설치 경로"`를 붙이세요.

<a id="tools"></a>

## 추가 도구와 연동

| 언제 쓰나요? | 사용할 도구 또는 키 |
|---|---|
| 웹페이지를 열어도 본문이 보이지 않을 때 | 내 컴퓨터의 Crawl4AI·Playwright, Crawl4AI 서버 주소 `CRAWL4AI_BASE_URL` 또는 `FIRECRAWL_API_KEY` |
| 다른 서비스로 이미지 속 글자를 읽을 때 | `OPENAI_API_KEY` 또는 `OPENROUTER_API_KEY` |
| 여러 회사의 점수나 메일 초안을 한꺼번에 검토할 때 | Jev의 `TYPESAFE_API_KEY` 또는 기존 `JEV_API_KEY`. 키가 없으면 키트의 기본 규칙으로 검사합니다. |
| 프록시 사용을 허용한 공개 사이트에 접속할 때 | `WEBSHARE_API_KEY`. 로그인이나 CAPTCHA를 우회하는 데 쓰면 안 됩니다. |
| 외부 앱을 연결할 때 | `COMPOSIO_CONSUMER_KEY`. 앱에 필요한 권한만 허용하세요. |

### 연결 상태 확인하기

`wizard.html`의 **선택 기능·볼트**에서 서비스를 고르고 `setup.json`을 저장한 경우에만 씁니다.

```sh
python3 outbound.py services status --config setup.json
```

`credential_present`가 `true`면 키트가 키를 찾은 겁니다. 실제로 연결되는지는 해당 기능을 실행해 확인하세요. `status` 대신 `plan`은 설정 계획을, `check`는 적용된 설정을 보여 줍니다. `connect`는 기존 키를 유지하고 새 키를 입력받습니다. 설치 위치를 바꿨다면 `--home "설치 경로"`를 붙이세요.

Jev를 쓰려면 키를 등록하고 `setup.json`에 `"jev_enabled": true`를 설정하세요. 초안도 검사하려면 `"jev_qa_drafts": true`를 추가하세요. `python3 outbound.py jev probe --home "설치 경로"`로 연결을 확인하세요.
