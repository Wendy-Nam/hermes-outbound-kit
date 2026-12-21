# Hermes 스킬과 개인 설정

Hermes에 키트를 설치했다면 원하는 일을 평소 말로 요청하세요. 특정 스킬을 직접 지정할 때만 아래 이름을 쓰면 됩니다.

| 하고 싶은 일 | 스킬 이름 |
|---|---|
| 제품 소개서로 고객과 구매 담당자 구분하기 | `profile-customizer`, `gtm-icp-brief` |
| 채용 공고와 투자 기사에서 고객 찾기 | `sales-job-sourcing`, `funding-signal-search` |
| 공공기관 사업이나 해외 협력사 조사하기 | `korean-public-research`, `overseas-partner-research` |
| 먼저 연락할 회사 고르기 | `outbound-scoring`, `gtm-list-qa` |
| 메일이나 LinkedIn 메시지를 쓰고 검토하기 | `cold-outreach-draft`, `linkedin-cold-messaging`, `gtm-copy-qa` |
| 회사별 연락 이력 관리하기 | `account-crm` |

## 내 설정은 어디에 있나요?

개인 설정은 Hermes가 쓰는 폴더(`$HERMES_HOME`)에 보관하세요. 스킬 파일을 직접 수정하면 업데이트할 때 해당 파일을 건너뜁니다.

| 파일 | 저장하는 내용 |
|---|---|
| `sales-profile.json`, `sender-profile.json`, `writing-style.json` | 고객 선정 기준, 보내는 사람 정보, 메일 말투 |
| `do-not-contact.txt`, `ats-targets.json` | 연락 금지 목록, 채용 공고를 확인할 회사 |
| `.env` | 선택 기능에 쓰는 API 키 |
| `gtm/accounts.json` | Obsidian 폴더를 쓰지 않을 때의 영업 기록 |

이 파일은 공유하지 마세요. `web-reader`는 주소를 Jina Reader로, `naver-news-search`는 검색어를 k-skill의 공개 프록시로 보냅니다. 로그인용 링크나 고객의 비공개 정보는 입력하지 마세요.

[스킬 출처와 라이선스](../../THIRD_PARTY_NOTICES.md)
