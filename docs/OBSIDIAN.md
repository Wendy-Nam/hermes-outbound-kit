# Obsidian에서 영업 기록 보기

<a id="open"></a>

## 영업 폴더 열기

Obsidian에서 **Open folder as vault**를 눌러 키트가 알려 준 영업 폴더를 선택합니다. 기본 폴더는 문서 폴더의 `Hermes-GTM`입니다. 서버에서는 Markdown 파일로 보관하고 필요할 때 PC에 옮겨서 엽니다.

| 파일 또는 폴더 | 확인할 내용 |
|---|---|
| `CRM Board.md` | 단계별 후보와 원문 근거 |
| `CRM/Organizations` · `LinkedIn` | 기관·회사 카드와 담당자별 연락 기록 |
| `GTM/Pipeline.md` | 회사별 영업 기회와 메시지 초안 |
| `Meetings` | 미팅 준비 자료와 후속 메일 |
| `Dashboard.md` | 실행 결과와 다음 작업 |

위키링크는 Obsidian 기본 기능으로 열 수 있습니다.

## 폴더를 만들거나 점검할 때

키트 폴더의 터미널에서 실행합니다. 아래 폴더 이름은 원하는 이름으로 바꿀 수 있습니다. Windows에서는 `python3` 대신 `py -3`을 씁니다.

```sh
python3 outbound.py vault init --vault ./sales-notes
python3 outbound.py vault audit --vault ./sales-notes
```

`python3 outbound.py vault run --vault ./sales-notes`로 연습용 데이터와 규칙 기반 초안을 확인할 수 있습니다. 수집기 JSON으로 바꾸려면 `--input output/job-postings.json`을 붙이세요. [입력 형식 예시](../pack/vault/seed/normalized-records.json)

회사가 확인된 자료만 `Accounts`, `Evidence`, `Scores`, `Drafts`에 반영됩니다. `Runs`에서 결과 없음, 수집 오류, 회사 확인 대기를 구분합니다. 점수는 근거 항목의 충실도를 나타냅니다.

## 초안 검토와 사용자 메모

- `Review` 노트에서 `decision`을 `approved`로 바꾸고, `approved_draft_hash`에 Draft의 `draft_content_hash`를 복사합니다. 초안이 바뀌면 새로 검토합니다. 반려는 `rejected`로 기록합니다. 발송은 직접 합니다.
- `Inbox/Brief.md`와 `Review`는 사람이 관리합니다. 자동 생성 노트에 쓰는 개인 메모는 `user-notes` 영역에 남기세요. GTM 계정은 `status`와 `## 사람 메모`, GTM 초안은 `review` 속성을 수정할 수 있습니다.
- 같은 입력으로 다시 실행하면 기존 결과를 재사용합니다. 키트가 만든 것으로 확인된 노트만 갱신하며, 같은 경로의 사용자 파일이나 심볼릭 링크를 만나면 중단합니다.
