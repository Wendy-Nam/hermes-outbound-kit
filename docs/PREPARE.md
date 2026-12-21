# 워크숍 준비

## 노트북에 준비하기

- Mac 또는 Windows 노트북과 충전기, 여유 공간 5GB
- 압축을 푼 키트 폴더, Python 3.11 이상
- 앱 설치에 회사 승인이 필요하면 워크숍 전에 확인

처음이라면 **내 컴퓨터 · Hermes Desktop · 채용 신호 · 연습 데이터 · 템플릿 초안**으로 시작합니다. 계정 없이 가상 후보, 근거, 초안, 결과 폴더까지 확인할 수 있습니다.

## 실습 시작

키트 폴더의 터미널을 열고 실행합니다. Windows에서는 `python3` 대신 `py -3`을 씁니다.

```sh
python3 outbound.py start --offline --no-launch
```

이미 쓰는 코딩 AI에 맡기려면 아래 문장을 보내세요.

> `agent-skill/hermes-outbound-setup/SKILL.md`를 읽고 설치를 도와줘. 비밀값은 터미널 숨김 입력으로 받을 수 있게 해줘.

별도로 설정 파일을 만들 때는 `wizard.html`을 사용합니다. 채용·투자·입찰·해외 실습에서 **내 파일**을 고른다면 CSV나 JSON을 준비합니다. 실시간 채용 게시판을 연결하려면 공개 Greenhouse·Lever·Ashby 게시판 식별자를 확인하세요.

## 봇을 연결할 때

| 채널 | 준비할 것 |
|---|---|
| Telegram | BotFather에서 `/newbot`으로 받은 토큰과 본인 숫자 ID. 1:1로 쓰려면 `/setjoingroups`를 꺼 두세요. |
| Discord | Discord Developer Portal의 봇 토큰과 본인 숫자 ID. 봇을 서버에 초대하고 **Message Content Intent**를 활성화하세요. |

`wizard.html`에서 채널과 사용자 ID를 설정하세요. 키트 폴더에서 `python3 outbound.py kit connect --config setup.json`을 실행해 토큰을 숨김 입력 칸에 붙여 넣습니다. 채팅과 `setup.json`에는 넣지 마세요.

`python3 outbound.py kit gateway`로 실행하세요. 별도 설치 경로를 쓰면 연결과 실행에 모두 같은 `--home`을 붙입니다. Telegram은 봇과의 1:1 채팅에서 **Start**를 누릅니다. 키 확인이 끝나면 본인 계정으로 메시지를 보내 답이 오는지 확인하세요.

장시간 실행할 때는 [서버와 예약 실행 안내](reference/OPERATIONS.md)를 참고하세요.
