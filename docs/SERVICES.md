# 기능별 준비물과 API 키

기본 조사에는 **별도 API 키가 필요 없습니다.** 아래 표에서 쓸 기능을 골라 준비하세요. 외부 서비스의 요금과 이용 한도가 적용될 수 있습니다.

| 하고 싶은 일 | 준비할 것 |
|---|---|
| 공공데이터 렌즈로 업체 목록 찾기 | 별도 키 없이 공개 데이터셋을 검색합니다. |
| 업무계획서·예산서 PDF 읽기 | Poppler의 `pdftotext` |
| 이미지 공고·스캔 읽기 | Tesseract와 한국어·영어 언어팩 |
| 나라장터 새 공고·변경 감시 | `DATA_GO_KR_API_KEY` · [발주계획](https://www.data.go.kr/data/15129462/openapi.do) · [사전규격](https://www.data.go.kr/data/15129437/openapi.do) · [입찰공고](https://www.data.go.kr/data/15129394/openapi.do) |
| LinkedIn 담당자 찾기 | 검색식·보유 CSV는 키 없이 사용. Apify 수집은 `APIFY_TOKEN` 필요. [Apify 설정](https://console.apify.com/settings/integrations) |
| 미팅 녹음 전사 | `GROQ_API_KEY` 필요. 작성한 미팅 메모는 키 없이 정리. [Groq 키 발급](https://console.groq.com/keys) |
| 영업 보드 보기 | Obsidian. 노트 파일은 텍스트 편집기로도 열 수 있습니다. |

<a id="tools"></a>

## 추가 도구와 연동

| 기능 | 사용할 도구 또는 키 |
|---|---|
| 화면이 비어 보이는 웹페이지 읽기 | 로컬 Crawl4AI·Playwright, `CRAWL4AI_BASE_URL` 또는 `FIRECRAWL_API_KEY` |
| 이미지 인식 대안 | `OPENAI_API_KEY` 또는 `OPENROUTER_API_KEY` |
| 대량 후보 채점·초안 검수 | Jev의 `TYPESAFE_API_KEY` 또는 기존 `JEV_API_KEY`. 키가 없으면 기본 규칙으로 검사합니다. |
| 허용된 공개 사이트용 프록시 | `WEBSHARE_API_KEY`. 로그인·CAPTCHA 우회는 금지합니다. |
| 외부 앱 연결 | `COMPOSIO_CONSUMER_KEY`. 앱에 필요한 권한만 연결합니다. |

<a id="keys"></a>

## 키 등록하기

1. `outbound.py`가 있는 폴더의 터미널을 엽니다. 아래 명령에서 키 이름을 바꿔 실행합니다. Windows에서는 `python3` 대신 `py -3`을 씁니다.
2. 화면에 표시되지 않는 입력 칸에 발급받은 값을 붙여 넣습니다. 채팅·`setup.json`·저장소에는 넣지 마세요.
3. `env status`에서 **설정됨**을 확인합니다. 권한과 서비스 응답은 해당 기능을 실행해 확인하세요.

```sh
python3 outbound.py env set --key DATA_GO_KR_API_KEY
python3 outbound.py env status
```

지울 키가 있으면 `python3 outbound.py env unset --key APIFY_TOKEN`에서 해당 이름으로 바꿔 실행하세요.

기본 키 파일은 macOS·Linux의 `~/.hermes-outbound/.env` 또는 Windows의 `%LOCALAPPDATA%\hermes-outbound\.env`입니다. 별도 설치 폴더를 쓰면 등록·조회·삭제에 같은 `--home "설치 경로"`를 붙이세요.

## 설치한 서비스 점검

`python3 outbound.py services status --config setup.json --home "설치 경로"`에서 선택한 서비스와 키 등록 여부를 봅니다. `status` 자리에 `plan`을 쓰면 적용 계획을, `check`를 쓰면 설치 반영 상태를 확인합니다. `connect`는 새 키 인증을 요청하고 기존 키를 보존합니다.

### Jev로 대량 검수하기

키 등록 후 `setup.json`에서 `"jev_enabled": true`로 설정합니다. 초안도 검사하려면 `"jev_qa_drafts": true`를 추가하세요. `python3 outbound.py jev probe --home "설치 경로"`로 연결을 확인합니다.
