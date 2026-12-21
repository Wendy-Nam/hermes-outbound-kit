# 설치와 첫 조사

인터넷에 연결된 컴퓨터에 [Python 3.11 이상](https://www.python.org/downloads/)과 **Hermes, Claude Code, Codex 중 하나**를 준비하세요. AI 앱에서 폴더를 열고 명령을 실행할 수 있어야 합니다.

<a id="ask"></a>

## 내 제품으로 고객 찾기

1. [키트 ZIP 파일](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip)을 받아 압축을 풉니다.
2. AI 앱에서 키트 폴더를 엽니다. 폴더가 여러 겹이면 **`outbound.py`가 들어 있는 폴더**를 고르세요.
3. 채팅창에 무엇을 팔고 누구를 찾는지 적습니다.

> 자사몰 게시판과 카카오톡 문의를 한 번에 관리하는 프로그램을 팔아. 요즘 상담 직원을 뽑는 국내 쇼핑몰을 찾아줘. 연락할 순서와 채용 공고 링크를 보고서로 보여줘.

AI가 알려 준 `index.html`을 브라우저에서 여세요. **원문 열기**를 눌러 어떤 상담 업무를 맡기는지 살펴보세요.

AI가 키트 사용법을 못 찾으면 “`AGENT-QUICKSTART.md`를 읽고 다시 조사해 줘”라고 덧붙이세요.

<a id="update"></a>

## 기존 키트 업데이트하기

- **ZIP으로 받았다면** 새 폴더에 압축을 푸세요. 기존 폴더에 `setup.json`이 있으면 이 파일만 복사하세요. 예전 폴더와 영업 기록은 그대로 두세요.
- **Git으로 받았다면** 직접 수정한 파일이 있는지 확인한 뒤 `main`에서 `git pull --ff-only`를 실행하세요.

앱에 키트를 연결해 뒀다면 새 폴더에서 아래 표의 연결 명령을 다시 실행하세요. Hermes 스킬도 설치했다면 `python3 outbound.py update --dry-run`으로 바뀔 파일을 확인한 뒤 `python3 outbound.py update`를 실행하세요.

## 추가 설정이 필요하다면

### 터미널 열기

- **Mac**에서 터미널을 열고 `cd`를 입력하세요. 스페이스바를 한 번 누르고 키트 폴더를 터미널로 끌어다 놓은 뒤 Enter를 누르세요.
- **Windows**에서 키트 폴더를 열고 주소창에 `powershell`을 입력한 뒤 Enter를 누르세요. 명령어의 `python3`은 `py -3`으로 바꿔 쓰세요.

Python 버전은 Mac에서 `python3 --version`, Windows에서 `py -3 --version`으로 확인합니다.

<a id="ai에서-키트-이름으로-불러오기"></a>

### 새 채팅에서 키트 불러오기

| 쓰는 앱 | 터미널에서 한 번만 실행 | 새 채팅에 입력 |
|---|---|---|
| Hermes | `python3 outbound.py connect hermes` | `/hermes-outbound-kit` |
| Claude Code | `python3 outbound.py connect claude` | `/hermes-outbound-kit` |
| Codex | `python3 outbound.py connect codex` | `$hermes-outbound-kit` |

<a id="cli"></a>

### 터미널에서 바로 조사하기

터미널에서 쓸 앱에 로그인한 뒤 `python3 outbound.py find --ai codex` 또는 `python3 outbound.py find --ai claude`를 실행하세요. 인증 오류가 나면 해당 앱에 다시 로그인하거나 열려 있는 대화에 직접 요청하세요. 요청문만 복사하려면 Mac은 `Find.command`, Windows는 `Find.bat`을 열고 1번을 고르세요.

<a id="hermes-install"></a>

### Hermes를 새로 설치하려면

`wizard.html`을 열고 **연습 데이터**를 선택하세요. **setup.json 생성 및 다운로드**를 누른 뒤 받은 파일을 `outbound.py` 옆에 놓으세요. 터미널에서 한 줄씩 실행합니다.

```sh
python3 outbound.py validate --config setup.json
python3 outbound.py start --offline --no-launch
```

`sample_ready`가 나오면 아래 명령으로 Hermes를 설치하고 AI 모델을 연결한 뒤 채팅을 여세요.

```sh
python3 outbound.py installer run --step engine --config setup.json
python3 outbound.py kit model
python3 outbound.py kit chat
```

[워크숍에서 연습하기](PREPARE.md)
