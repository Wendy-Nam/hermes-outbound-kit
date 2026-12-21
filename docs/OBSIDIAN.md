# Obsidian에서 영업 기록 보기

<a id="open"></a>

## 영업 폴더 열기

Obsidian에서 **Open folder as vault**를 누르고 키트가 알려 준 영업 폴더를 선택하세요. 따로 바꾸지 않았다면 문서 폴더의 `Hermes-GTM`입니다. 서버에서 키트를 쓰는 경우에는 Markdown 파일을 내 컴퓨터로 가져와 엽니다.

| 보고 싶은 내용 | 열어 볼 파일이나 폴더 |
|---|---|
| 단계별 후보와 원문 링크 | `CRM Board.md` |
| 회사 정보와 담당자별 연락 기록 | `CRM/Organizations` · `LinkedIn` |
| 회사별 영업 기회와 메시지 초안 | `GTM/Pipeline.md` |
| 미팅 준비 자료와 후속 메일 | `Meetings` |
| 조사 결과와 다음 할 일 | `Dashboard.md` |

노트에 있는 `[[이름]]` 링크를 누르면 연결된 노트가 열립니다.

## 연습용 영업 폴더 만들기

`outbound.py`가 있는 폴더에서 터미널을 열고 아래 명령을 한 줄씩 실행하세요. Windows에서는 `python3`을 `py -3`으로 바꾸세요.

```sh
python3 outbound.py vault init --vault ./sales-notes
python3 outbound.py vault run --vault ./sales-notes
python3 outbound.py vault audit --vault ./sales-notes
```

첫 줄은 `sales-notes` 폴더를 만듭니다. 둘째 줄을 실행하면 연습 자료와 템플릿으로 만든 초안이 그 폴더에 생깁니다. 마지막 줄은 파일과 링크를 점검합니다.

내 자료를 넣으려면 예시와 같은 형식의 JSON을 준비하세요. 둘째 줄 끝에 `--input pack/vault/seed/normalized-records.json`을 붙이고 예시 파일 경로를 내 파일 경로로 바꾸면 됩니다. [키트가 읽는 JSON 예시](../pack/vault/seed/normalized-records.json)

회사를 확인한 자료만 `Accounts`, `Evidence`, `Scores`, `Drafts`에 들어갑니다. 결과가 없거나 오류가 났다면 `Runs`를 여세요. 회사 확인을 기다리는 자료도 여기서 볼 수 있습니다. `Scores`의 점수는 근거가 얼마나 갖춰졌는지 보여 줍니다.

## 초안 검토하고 메모 남기기

- 초안을 승인하려면 `Review` 노트의 `decision`을 `approved`로 바꿉니다. 초안 노트의 `draft_content_hash` 값을 `approved_draft_hash`에 붙여 넣으세요. 초안이 바뀌면 다시 검토합니다. 반려할 때는 `rejected`를 입력하세요. 메일은 직접 보냅니다.
- `Inbox/Brief.md`와 `Review`는 직접 편집하세요. 키트가 만든 노트는 `user-notes`에 메모를 쓰면 다음 실행에도 남습니다. `GTM/Accounts` 노트에서는 `status`와 `## 사람 메모`, `GTM/Drafts` 노트에서는 `review`를 고칠 수 있습니다.
- 같은 자료로 다시 실행하면 기존 결과를 씁니다. 키트가 만든 노트만 갱신합니다. 저장할 자리에 직접 만든 파일이나 다른 파일을 가리키는 링크(심볼릭 링크)가 있으면 키트가 작업을 멈춥니다.
