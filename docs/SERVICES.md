# 기능별 준비물과 API 키

[프로젝트 소개](../README.md) · [사용법](README.md) · [첫 조사](START.md#ask) · [추가 도구와 연동](#tools) · [키 등록 방법](#keys)

**처음 조사할 때는 별도 API 키가 필요 없습니다.** 지금 쓰는 AI에서 제품과 고객을 설명하면 공개 자료를 찾아볼 수 있습니다. 아래 표에서 추가로 하고 싶은 일만 고르세요. 사용 중인 AI와 선택한 외부 서비스의 요금과 이용 한도가 적용됩니다.

## 필요한 기능 고르기

| 하고 싶은 일 | 무엇을 준비하나요? |
|---|---|
| 공공데이터 렌즈로 업체 목록이 있는 자료 찾기 | API 키 없이 사용할 수 있습니다. 자료 이름, 열 이름, 활용 계획을 확인합니다. |
| 업무계획서·예산서 PDF 읽기 | Poppler의 `pdftotext`를 설치합니다. PDF의 텍스트를 읽습니다. |
| 이미지 공고·스캔 문서 읽기 | Tesseract와 한국어·영어 언어팩을 설치합니다. |
| 나라장터의 새 공고와 변경 사항 확인 | 공공데이터포털에서 필요한 API 활용을 신청하고 `DATA_GO_KR_API_KEY`를 등록합니다. [발주계획](https://www.data.go.kr/data/15129462/openapi.do) · [사전규격](https://www.data.go.kr/data/15129437/openapi.do) · [입찰공고](https://www.data.go.kr/data/15129394/openapi.do) |
| LinkedIn 담당자 찾기 | 검색식 생성과 보유 CSV 정리에는 키가 필요 없습니다. Apify를 사용할 때 `APIFY_TOKEN`을 등록합니다. [Apify 설정](https://console.apify.com/settings/integrations) |
| 미팅 녹음 파일을 글로 바꾸기 | `GROQ_API_KEY`를 등록합니다. 예를 들어 Plaud에서 받은 녹음 파일을 글로 바꿀 수 있습니다. 회의 메모를 직접 넣어 정리할 때는 키가 필요 없습니다. [Groq 키 발급](https://console.groq.com/keys) |
| 영업 보드를 화면으로 보기 | Obsidian을 설치합니다. 저장된 노트 파일은 텍스트 편집기로도 읽을 수 있습니다. [영업 보드 사용법](OBSIDIAN.md) |

<a id="tools"></a>

## 추가 도구와 연동

| 기능 | 사용할 도구 또는 키 |
|---|---|
| 화면이 비어 보이는 웹페이지 읽기 | 로컬 Crawl4AI·Playwright, Crawl4AI 서버 주소 `CRAWL4AI_BASE_URL` 또는 `FIRECRAWL_API_KEY` |
| 이미지 인식 대안 | `OPENAI_API_KEY` 또는 `OPENROUTER_API_KEY` |
| 대량 후보 채점·초안 검수 보조 | Jev의 `TYPESAFE_API_KEY`. 키가 없으면 기본 규칙으로 검사합니다. |
| 허용된 공개 사이트용 프록시 | `WEBSHARE_API_KEY`. 로그인·CAPTCHA 우회는 금지합니다. |
| 외부 앱 연결 | `COMPOSIO_CONSUMER_KEY`. 앱에서 필요한 권한만 연결합니다. |

<a id="keys"></a>

## 키 등록하기

1. 위의 두 표에서 필요한 키 이름을 확인한 뒤 해당 서비스에서 키나 토큰을 발급받습니다.
2. `outbound.py`가 보이는 키트 폴더에서 터미널을 엽니다. [터미널 여는 방법](START.md#python-확인)
3. 아래 명령의 마지막 단어를 표에 나온 키 이름으로 바꿔 실행합니다. 나라장터 키를 등록할 때는 그대로 입력하세요. Windows에서는 `python3` 대신 `py -3`을 씁니다.

   ```sh
   python3 outbound.py env set --key DATA_GO_KR_API_KEY
   ```

4. 입력 안내가 뜨면 발급받은 키 값을 붙여 넣고 Enter를 누릅니다. 입력하는 값은 화면에 보이지 않습니다. 키 값은 이 입력창에만 붙여 넣으세요. 채팅, `setup.json`, 공개 저장소에는 넣지 마세요.
5. 다음 명령을 실행해 키 이름 옆에 **설정됨**이 나오는지 확인합니다. 무료 로컬 도구인 Crawl4AI·Playwright·Tesseract의 설정 상태도 볼 수 있습니다.

   ```sh
   python3 outbound.py env status
   ```

**설정됨**은 키를 찾았다는 뜻입니다. 서비스 응답이나 키 권한 확인은 해당 기능을 실행해 확인하세요. 등록·상태 확인은 API 호출 없이 진행됩니다.

키는 기본 경로의 `.env`에 저장됩니다. macOS·Linux는 `~/.hermes-outbound/.env`, Windows는 `%LOCALAPPDATA%\hermes-outbound\.env`입니다. 별도 설치 폴더를 사용 중이라면 같은 경로를 등록·조회·삭제 명령에 `--home "설치 경로"`로 지정하세요. macOS·Linux의 키 파일 권한은 `0600`입니다.

키를 지우려면 원하는 키 이름으로 아래 명령을 실행하세요.

```sh
python3 outbound.py env unset --key APIFY_TOKEN
```

## 기존 설치에서 서비스 설정을 확인하는 명령

아래 명령은 `setup.json`의 `services`에서 선택한 서비스만 대상으로 합니다. `--home`에는 사용 중인 설치 폴더를 지정하세요. 아래는 macOS·Linux 기본 위치 예시입니다. Windows 기본 위치는 PowerShell에서 `--home "$env:LOCALAPPDATA\hermes-outbound"`로 지정합니다.

| 명령 | 확인하거나 바꾸는 내용 |
|---|---|
| `python3 outbound.py services plan --config setup.json --home ~/.hermes-outbound` | 키 값을 담지 않은 적용 계획 파일을 씁니다. |
| `python3 outbound.py services status --config setup.json --home ~/.hermes-outbound` | 선택한 서비스와 키 등록 여부를 표시합니다. |
| `python3 outbound.py services connect --config setup.json --home ~/.hermes-outbound` | 새 키가 필요한 서비스의 인증을 요청합니다. 기존 키는 보존합니다. |
| `python3 outbound.py services check --config setup.json --home ~/.hermes-outbound` | 설치 설정에 연결 정보가 반영됐는지 확인합니다. |

새 키의 인증 확인에서 `auth_valid: true`가 나오면 서비스가 인증 요청을 받아들였다는 뜻입니다. 실제 녹음 전사나 유료 Apify 수집은 원하는 작업을 따로 실행합니다. 발송은 직접 합니다.

### Jev로 대량 검수하기

[키 등록 방법](#keys)에 따라 `TYPESAFE_API_KEY`를 등록하세요. 기존에 `JEV_API_KEY`를 등록했다면 그대로 사용할 수 있습니다. `setup.json`에서 `"jev_enabled": true`로 설정합니다. 초안도 검사하려면 `"jev_qa_drafts": true`를 추가하세요.

```sh
python3 outbound.py jev probe --home ~/.hermes-outbound
```

Windows에서는 위의 설치 경로를 본인의 경로로 바꾸세요. 키가 없거나 연결에 실패하면 기본 규칙으로 검사합니다.
