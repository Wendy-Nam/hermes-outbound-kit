# 워크숍 전날 준비할 것

Mac 또는 Windows 노트북과 충전기를 챙기세요. 노트북에는 여유 공간 5GB, Python 3.11 이상, 압축을 푼 키트 폴더가 필요합니다. 회사 노트북이라면 앱 설치에 승인이 필요한지도 확인하세요.

## 가상 고객으로 연습하기

계정 없이도 고객을 찾고 메일 초안을 확인하는 과정을 연습할 수 있습니다.

1. 키트 폴더에서 `wizard.html`을 열고 **채용공고에서 변화 신호 찾기**와 **연습 데이터**를 고르세요. 나머지는 기본값(내 컴퓨터, Hermes Desktop, 규칙 기반 템플릿)으로 두세요.
2. **setup.json 생성 및 다운로드**를 누르세요. 내려받은 `setup.json`을 `outbound.py`가 있는 폴더로 옮기세요.
3. 그 폴더에서 터미널을 열고 아래 명령을 실행하세요. Windows에서는 `python3` 대신 `py -3`을 쓰세요.

```sh
python3 outbound.py start --offline --no-launch
```

`sample_ready`가 뜨면 **결과 폴더** 뒤의 경로를 복사하세요. Finder나 파일 탐색기에서 그 폴더를 열고 `Dashboard.md`에서 실행 기록을, `GTM/Pipeline.md`에서 가상 고객을 확인하세요. 메일은 발송되지 않습니다.

설치가 막히면 키트 폴더를 연 AI 앱에 이렇게 요청하세요.

> `agent-skill/hermes-outbound-setup/SKILL.md`를 읽고 설치를 도와줘. 비밀번호나 토큰은 내가 터미널에 직접 입력할게. 입력한 글자가 화면에 보이지 않게 해 줘.

## 내 자료로 실습하려면

채용, 투자, 입찰, 해외 영업 자료가 있다면 `wizard.html`에서 **내 CSV/JSON 파일 가져오기**를 고르세요. Greenhouse, Lever, Ashby와 연결하려면 공개 채용 게시판 주소에서 회사별 게시판 이름을 확인하세요. 응답이 5MiB를 넘으면 읽지 못합니다. 이때는 필요한 공고를 CSV로 준비하세요.

## Telegram이나 Discord로 대화하려면

토큰은 봇에 접속할 때 쓰는 비밀번호입니다.

| 앱 | 준비할 것 |
|---|---|
| Telegram | BotFather에서 `/newbot`으로 받은 토큰과 내 숫자 ID. 1:1로만 쓰려면 `/setjoingroups`를 끄세요. |
| Discord | Discord Developer Portal에서 받은 봇 토큰과 내 숫자 ID. 봇을 서버에 초대하고 **Message Content Intent**를 켜세요. |

1. `wizard.html`에서 **대화 장소**를 고르고 **내 숫자 사용자 ID**를 입력한 뒤 `setup.json`을 다시 저장하세요.
2. `python3 outbound.py kit connect --config setup.json`을 실행하세요. 토큰은 터미널에서 입력을 요청할 때만 붙여 넣으세요. 채팅이나 `setup.json`에 남기지 마세요.
3. `python3 outbound.py kit gateway`를 실행하세요. Telegram에서는 봇과의 1:1 채팅에서 **Start**를 누르세요. 내 계정으로 메시지를 보내 답이 오는지 확인하세요.

설치 폴더를 따로 지정했다면 두 명령에 같은 `--home` 경로를 붙이세요. [서버에서 계속 실행하기](reference/OPERATIONS.md)
