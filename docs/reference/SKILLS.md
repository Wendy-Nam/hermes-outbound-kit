# Hermes 스킬과 개인 설정

Hermes에서는 하려는 일을 채팅에 그대로 쓰세요. 예를 들어 “제품 소개서를 보고 어느 부서에 먼저 연락하면 좋을지 알려줘”라고 물어볼 수 있습니다. 스킬을 직접 골라 쓰고 싶다면 아래 이름을 쓰세요.

| 하고 싶은 일 | 스킬 이름 |
|---|---|
| 제품 소개서를 읽고 누가 쓰고 누가 살지 알아보기 | `profile-customizer`, `gtm-icp-brief` |
| 채용 공고와 투자 기사에서 고객 찾기 | `sales-job-sourcing`, `funding-signal-search` |
| 공공기관 사업이나 해외 협력사 알아보기 | `korean-public-research`, `overseas-partner-research` |
| 먼저 연락할 회사 고르기 | `outbound-scoring`, `gtm-list-qa` |
| 메일과 LinkedIn 메시지 초안 쓰고 확인하기 | `cold-outreach-draft`, `linkedin-cold-messaging`, `gtm-copy-qa` |
| 회사별로 연락한 내용 정리하기 | `account-crm` |

## 내 설정 파일 찾기

아래 파일은 Hermes가 설정을 읽고 쓰는 폴더(`$HERMES_HOME`)에 있습니다. 직접 고친 스킬 파일은 업데이트해도 그대로 남습니다.

| 찾고 있는 설정이나 기록 | 파일 |
|---|---|
| 고객을 고르는 기준 | `sales-profile.json` |
| 보내는 사람 정보와 메일 말투 | `sender-profile.json`, `writing-style.json` |
| 연락 금지 목록과 채용 공고를 찾아볼 회사 | `do-not-contact.txt`, `ats-targets.json` |
| 선택 기능에 쓰는 API 키 | `.env` |
| Obsidian을 쓰지 않을 때 저장하는 영업 기록 | `gtm/accounts.json` |

설정 파일은 공유하지 마세요. `web-reader`는 링크 주소를 Jina Reader에 보냅니다. `naver-news-search`는 k-skill의 공개 검색 중계 서비스에 검색어를 보냅니다. 두 스킬에 로그인용 링크나 고객의 비공개 정보를 넣지 마세요.

[스킬 출처와 라이선스](../../THIRD_PARTY_NOTICES.md)
