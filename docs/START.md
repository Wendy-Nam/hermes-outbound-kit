# 설치와 첫 조사

이미 설치했다면 [영업 5단계 사용법](README.md)이나 [기존 버전 업데이트](#update)를 선택하세요.

<a id="ask"></a>

## 1. 키트 내려받기

**Python 3.11 이상, 인터넷, 키트 폴더에서 명령을 실행할 수 있는 Hermes·Claude Code·Codex 중 하나**가 필요합니다. 기본 조사에는 별도 API 키나 로컬 모델이 필요 없습니다. [Python 확인 방법](#python-확인)

1. [ZIP 받기](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip)를 눌러 압축을 풉니다.
2. AI 앱에서 압축을 푼 키트 폴더를 작업 폴더로 엽니다.

## 2. 첫 고객 찾기
제품과 찾고 싶은 고객을 아래처럼 채팅에 입력하세요.

> 자사몰 게시판과 카카오톡 문의를 한 화면에 모아 주는 상담 프로그램을 팔아. 최근 고객 상담 직원을 뽑는 국내 쇼핑몰을 찾아줘. 어디에 먼저 연락하면 좋을지 채용 공고 링크와 함께 알려줘.

AI가 알려 준 `index.html`을 열고 첫 번째 회사의 **원문 열기**를 누르세요. 공고에 어떤 상담 채널이 적혀 있는지 확인하세요. ‘메신저’라고만 쓰여 있다면 카카오톡 사용 여부는 첫 연락에서 물어보세요.

**화면을 먼저 보고 싶다면** ZIP 안의 `samples/public/demo.html`을 브라우저로 여세요. 설치나 로그인 없이 가상의 공공영업 조사 보고서를 볼 수 있습니다.

AI가 키트 사용법을 찾지 못하면 “이 폴더의 AGENT-QUICKSTART.md를 읽고 방금 요청한 조사를 진행해 줘”라고 덧붙이세요.

## 3. 후보를 고르고 제안 준비하기

[영업 5단계 사용법](README.md)에서 후보 검증, 메일 작성, 미팅 정리까지 이어갈 수 있습니다. 나라장터 실시간 감시나 녹음 전사 등이 필요할 때만 [준비물과 API 키](SERVICES.md)를 확인하세요.

## 선택 설정과 문제 해결

### Python 확인

터미널을 키트 폴더에서 엽니다. 압축을 푼 폴더에 `outbound.py`가 보이면 맞는 위치입니다.

| 운영체제 | 터미널 여는 법 | 버전 확인 |
|---|---|---|
| macOS | 터미널에서 `cd`와 공백을 입력하고 폴더를 창에 끌어놓은 뒤 Enter를 누릅니다. | `python3 --version` |
| Windows | 탐색기에서 키트 폴더를 연 뒤 주소창에 `powershell`을 입력하고 Enter를 누릅니다. | `py -3 --version` |

Python이 없거나 버전이 3.11보다 낮으면 설치 후 터미널을 다시 여세요. Windows에서는 아래 예시의 `python3`을 `py -3`으로 바꾸세요. [Python 공식 다운로드](https://www.python.org/downloads/)

### AI에서 키트 이름으로 불러오기

자주 쓸 때만 설정하세요. 키트 폴더의 터미널에서 쓰는 앱에 해당하는 한 줄을 실행합니다.

| 앱 | 연결 명령 | 새 채팅에서 선택 |
|---|---|---|
| Hermes | `python3 outbound.py connect hermes` | `/hermes-outbound-kit` |
| Claude Code | `python3 outbound.py connect claude` | `/hermes-outbound-kit` |
| Codex | `python3 outbound.py connect codex` | `$hermes-outbound-kit` |

`--dry-run`을 붙이면 설치 위치를 미리 볼 수 있습니다. 별도 설정 폴더를 쓰면 `--home "경로"`에 `skills` 폴더를 담는 위치를 지정하세요.

<a id="hermes-install"></a>

## 새 Hermes 설치 전에 연습하기

이미 쓰는 AI로 첫 조사를 마쳤다면 이 과정은 건너뛰세요. [워크숍·서버 준비](PREPARE.md)

1. 키트 폴더의 `wizard.html`을 브라우저에서 엽니다. 직군을 고르고 제품과 고객을 수정하세요.
2. **연습 데이터**, **규칙 기반 템플릿**, **Desktop**, **이 기기의 터미널에서 실행**, **터미널 화면**, **나중에 연결 · 샘플 먼저**를 선택합니다. 추가 서비스, 메신저, 예약은 비워 둡니다.
3. **setup.json 생성 및 다운로드**를 눌러 받은 파일을 키트 폴더에 넣고 아래 명령을 실행합니다.

```sh
python3 outbound.py validate --config setup.json
python3 outbound.py start --offline --no-launch
```

`sample_ready`가 표시되면 출력에 나오는 `vault` 폴더에서 `Dashboard.md`와 `GTM/Pipeline.md`를 확인하세요. 기본 위치는 문서 폴더 안의 `Hermes-GTM`입니다. 이 결과에는 가상의 회사와 초안이 들어 있습니다. [Obsidian에서 열기](OBSIDIAN.md)

### 새 Hermes 설치와 대화 연결

연습을 마쳤다면 같은 폴더에서 엔진을 설치하고 모델 연결 방법을 선택합니다. 선택한 모델에 따라 로그인이나 이용료가 필요할 수 있습니다.

```sh
python3 outbound.py installer run --step engine --config setup.json
python3 outbound.py kit model
python3 outbound.py kit chat
```

채팅이 열리면 [첫 조사 요청문](../README.md#first)을 사용하세요. 이미 쓰는 Hermes가 있다면 평소 방식으로 열어도 됩니다.

<a id="cli"></a>

## 터미널에서 조사 시작하기

Mac에서는 `Find.command`, Windows에서는 `Find.bat`을 더블클릭하세요. **1. 열린 AI 대화에 붙여 넣기**를 선택하면 요청문을 복사할 수 있습니다.

로그인한 Codex CLI나 Claude Code CLI로 바로 실행하려면 해당 명령을 고르세요. 저장된 제품이 없다면 실행 중에 입력합니다.

```sh
python3 outbound.py find --ai codex
python3 outbound.py find --ai claude
```

저장된 제품 대신 다른 제품으로 조사할 때는 `--product "제품과 사용 현장"`을 붙이세요. 별도로 저장한 설정 파일은 `--config "파일 경로"`로 지정합니다. [기능별 터미널 명령](MANUAL.md)

<a id="update"></a>

## 기존 버전 업데이트

- **ZIP을 받았다면** 새 ZIP을 다른 폴더에 풉니다. 제품 설정을 유지하려면 기존 `setup.json`의 사본만 새 폴더에 넣으세요. Obsidian 노트와 결과, 인증 파일은 기존 위치에서 사용합니다.
- **Git으로 설치했다면** 작업 내용이 남아 있는지 확인한 뒤 `main` 브랜치에서 `git pull --ff-only`를 실행하세요.
- **AI 앱에 연결했다면** 새 키트 폴더에서 [연결 명령](#ai에서-키트-이름으로-불러오기)을 다시 실행하세요.
- **기존에 설치한 Hermes 영업 스킬을 갱신한다면** 새 폴더에서 변경 내용을 미리 본 뒤 업데이트하세요. 별도 설치 위치를 쓴다면 두 명령에 같은 `--home "설치 경로"`를 붙입니다.

  ```sh
  python3 outbound.py update --dry-run
  python3 outbound.py update
  ```

업데이트는 직접 수정한 스킬과 고객 설정을 보존합니다. 교체한 파일의 사본은 설치 폴더의 `.outbound-kit/backups`에 남습니다.

[프로젝트 소개](../README.md) · [라이선스](../LICENSE)
