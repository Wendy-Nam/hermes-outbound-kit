# 설치와 첫 조사

**준비물**　[Python 3.11 이상](https://www.python.org/downloads/), 인터넷, 폴더에서 명령을 실행할 수 있는 Hermes·Claude Code·Codex 중 하나

<a id="ask"></a>

1. [ZIP 받기](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip)를 눌러 압축을 풉니다.
2. AI 앱에서 `outbound.py`가 보이는 폴더를 열고 아래처럼 요청하세요.
   > 이 키트로 체육센터 출입 키오스크를 제안할 지자체를 찾아줘. 원문 링크와 함께 보고서로 보여줘.
3. AI가 알려 준 `index.html`을 열고 첫 번째 후보의 원문을 확인하세요.

AI가 사용법을 찾지 못하면 “`AGENT-QUICKSTART.md`를 읽고 다시 조사해 줘”라고 덧붙이세요.

<a id="update"></a>

## 기존 버전 업데이트

- **ZIP**은 새 폴더에 풀고 기존 `setup.json`만 복사하세요. 기존 폴더와 영업 노트는 그대로 두세요.
- **Git**은 로컬 변경을 확인한 뒤 `main`에서 `git pull --ff-only`를 실행하세요.
- AI에 키트를 연결했다면 새 폴더에서 아래 연결 명령을 다시 실행하세요. 설치한 Hermes 스킬은 `python3 outbound.py update --dry-run`으로 확인한 뒤 `python3 outbound.py update`로 갱신합니다.

## 선택 설정

### Python 확인

Mac은 터미널에서 `cd`와 공백을 입력하고 키트 폴더를 끌어놓은 뒤 Enter를 누릅니다. Windows는 폴더 주소창에 `powershell`을 입력하고 Enter를 누릅니다.

`python3 --version`으로 버전을 확인하세요. Windows에서는 모든 명령의 `python3`을 `py -3`으로 바꾸세요.

<a id="ai에서-키트-이름으로-불러오기"></a>

### 새 채팅에서도 키트 불러오기

| 앱 | 키트 폴더에서 한 번 실행 | 새 채팅에서 입력 |
|---|---|---|
| Hermes | `python3 outbound.py connect hermes` | `/hermes-outbound-kit` |
| Claude Code | `python3 outbound.py connect claude` | `/hermes-outbound-kit` |
| Codex | `python3 outbound.py connect codex` | `$hermes-outbound-kit` |

<a id="cli"></a>

**터미널에서 바로 조사하려면** 로그인한 앱에 맞춰 `python3 outbound.py find --ai codex` 또는 `python3 outbound.py find --ai claude`를 실행하세요. 요청문만 복사하려면 Mac은 `Find.command`, Windows는 `Find.bat`을 열고 1번을 선택하세요.

<a id="hermes-install"></a>

### Hermes를 새로 설치할 때만

`wizard.html`에서 연습 데이터를 선택해 `setup.json`을 키트 폴더에 저장하세요. 아래 두 명령으로 가상 고객을 확인한 후 설치를 진행하세요.

```sh
python3 outbound.py validate --config setup.json
python3 outbound.py start --offline --no-launch
```

`sample_ready`가 나오면 `python3 outbound.py installer run --step engine --config setup.json`으로 설치합니다. `python3 outbound.py kit model`로 모델을 연결한 뒤 `python3 outbound.py kit chat`을 실행하세요. [워크숍·서버 준비](PREPARE.md)
