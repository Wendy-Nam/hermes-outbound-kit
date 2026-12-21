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

## 봇이나 서버를 쓸 때

| 선택 기능 | 준비할 것 |
|---|---|
| AI 초안 | Hermes에서 지원하는 모델 로그인 또는 API 인증. 웹 구독과 API 권한은 별도로 확인합니다. |
| Telegram | BotFather의 봇 토큰과 본인 숫자 ID |
| Discord | 봇 토큰, 본인 숫자 ID, 초대한 서버와 Message Content Intent |
| Linux 서버 | 서버 주소, 사용자 이름, SSH 포트, 내 컴퓨터에 보관할 개인키. 서버에는 `.pub` 공개키만 등록합니다. [서버 접속 절차](reference/SERVER-ACCESS.md) |

토큰은 키트의 터미널 숨김 입력에 넣으세요. 채팅·`setup.json`·ZIP에는 넣지 마세요.

서버에서는 키트 설치와 gateway에 같은 `HERMES_HOME`을 사용합니다. 메시지 왕복과 수동 실행을 먼저 확인하고, 예약 실행이나 시스템 서비스를 설정할 때 기존 Hermes 서비스와의 충돌 및 재부팅 후 복구를 점검하세요. [서버 운영 절차](reference/OPERATIONS.md)
