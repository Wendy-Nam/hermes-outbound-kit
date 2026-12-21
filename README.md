# Hermes Outbound Kit

제품을 한 문장으로 설명하면 AI가 **국내외 잠재 고객과 지금 연락할 만한 이유**를 찾아줍니다. 메일은 초안까지만 작성하고 발송은 직접 합니다.

<a id="keys"></a>

[ZIP 받기](https://github.com/Wendy-Nam/hermes-outbound-kit/archive/refs/heads/main.zip) · [설치](docs/START.md) · [준비물과 API 키](docs/SERVICES.md) · [사용법](docs/README.md)

![고객 정의, 고객 발굴, 후보 검증, 제안 작성, 영업 관리](docs/images/outbound-guide.png)

<a id="ready"></a>
<a id="first"></a>

## 내 제품으로 시작하기

[Python 3.11 이상](https://www.python.org/downloads/), 인터넷, **Hermes·Claude Code·Codex 중 하나**가 필요합니다. 기본 조사에는 별도 API 키나 로컬 모델이 필요 없습니다.

1. ZIP을 풀고 사용 중인 AI에서 `outbound.py`가 있는 폴더를 여세요.
2. 제품과 고객을 바꿔 아래 문장을 채팅에 넣으세요.

   > AGENT-QUICKSTART.md를 읽고 지금 대화에서 조사해 줘. 수도관에서 물이 새는 곳을 소리로 찾는 장비를 팔아. 국내 누수 탐사 업체와 해외 유통사를 찾아서 회사별로 연락할 이유와 원문 링크를 보여줘.

3. AI가 알려준 `output/…/index.html`을 열고 후보별 근거를 확인하세요.

<a id="features"></a>

## 필요한 단계부터 골라 보세요

| 단계별 안내 | 할 수 있는 일 |
|---|---|
| <a id="profile"></a>[1. 고객 정의](docs/01-profile.md) | 제품을 쓰는 사람과 구매하는 사람을 구분합니다. |
| <a id="discover"></a>[2. 고객 발굴](docs/README.md#markets) | [국내 민간](docs/02-private.md) 채용·투자 소식<br>[국내 공공](docs/02-public.md) 회의록·예산·입찰 공고<br>[해외](docs/02-overseas.md) 구매 요청·현지 유통사 |
| <a id="verify"></a>[3. 후보 검증](docs/03-verify.md) | 원문과 마감일을 확인하고 먼저 연락할 곳을 고릅니다. |
| <a id="outreach"></a>[4. 제안 작성](docs/04-outreach.md) | 내 말투로 메일과 LinkedIn 메시지를 씁니다. |
| <a id="manage"></a>[5. 영업 관리](docs/05-manage.md) | 답장, 미팅에서 약속한 일, 다음 연락일을 기록합니다. |

<a id="update"></a>

[기존 사용자 업데이트](docs/START.md#update) · [명령어 매뉴얼](docs/MANUAL.md) · [라이선스](LICENSE)
