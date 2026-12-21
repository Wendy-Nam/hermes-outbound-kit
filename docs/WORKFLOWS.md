# 실행 가능한 아웃바운드 워크플로

[설치와 첫 실행](START.md)을 마쳤다면 가진 정보와 원하는 결과에 맞춰 시작 경로를 고르세요.

| 지금 가지고 있는 정보 | 시작할 곳 | 결과 |
|---|---|---|
| 제품 설명과 판매 대상 | Hermes에 국내 조사 요청 또는 `radar` | 채널을 고른 이유, 공개 원문, 회사·기관별 다음 확인 사항 |
| 공공기관·사업·회계연도 | `public auto` | 회의록·업무계획·확정예산 대조와 연결한 공고 |
| 해외에 팔 제품 설명 | Hermes에 해외 조사 요청 또는 `overseas discover` | 선택한 국가와 채널, 공급 요청과 현지 파트너 후보, 원문 |
| 지정 채용·투자·입찰 소스나 가져올 파일 | `run` | 정리된 근거, 적합도 점수, 초안, Obsidian 검토 노트 |

공공기관과 사업을 모르겠다면 `public search`로 회의록부터 찾으세요. `public demo`는 인터넷 연결 없이 보고서 구조를 확인하는 가상 실습입니다. 국내외 조사 결과를 받으면 원문에서 날짜와 상대 역할을 확인하세요. 구매 요청, 기존 거래 기록, 협력 후보에 따라 다음 확인 사항이 달라집니다. [국내 영업기회 조사](RADAR.md) · [공공영업 사용법](PUBLIC-SALES.md) · [해외영업 사용법](WORLD.md)

## 정해진 소스를 반복 수집하기

`python3 outbound.py run`은 선택한 소스를 읽고 근거, 보수적 점수, 초안, Obsidian 검토 노트를 만듭니다. 아래는 이 명령에서 쓰는 시나리오와 입출력 규격입니다.

## 시나리오

| 새 ID | setup.json 호환값 | record type | live 범위 |
|---|---|---|---|
| `job_signal` | `jobs` | `job_posting` | 원티드(상세 JD)·사람인·잡코리아·점핏·Greenhouse/Lever/Ashby/Greeting 멀티 보드 + 중복 병합 |
| `funding_signal` | `funding` | `funding_signal` | Platum·VentureSquare 공개 WordPress API + 원티드 채용 현황 자동 보강 |
| `tender_watch` | `tenders` | `procurement` | 나라장터(G2B) 공공데이터 OpenAPI(`DATA_GO_KR_API_KEY`) 또는 공식 export `file` 모드 (3단계 차분 감시는 `outbound.py g2b`) |
| `overseas_partner` | `overseas` | `overseas_partner` | 지정 공개 RSS/Atom 피드 또는 글로벌 ATS Korea/APAC 공고, 또는 `file` 모드 (`outbound.py overseas`) |

지원하지 않거나 키가 없는 live 모드는 빈 성공으로 위장하지 않고 명확한 오류/안내를 반환합니다.
접근 차단(401/403/429), 응답 형식 변경도 `empty`와 구분되며 로그인/CAPTCHA 우회는 하지 않습니다.
선택 옵션으로 `TYPESAFE_API_KEY`(또는 `JEV_API_KEY`)와 `"jev_enabled": true`를 켜면 대량 계정 사전 필터링·적합/긴급 채점·초안 과장/환각 검수를 고속 처리하고, 미설정/실패 시 로컬 규칙 채점(`account_score.py`)으로 자동 폴백합니다.

## 오프라인 샘플부터 실행하기

```bash
python3 outbound.py run \
  --config setup.example.json \
  --home ~/.hermes-outbound \
  --output ./output \
  --vault ./OutboundVault \
  --source-mode sample \
  --draft-mode template
```

위 명령은 저장소에 동봉된 예시 설정을 사용합니다. 실제 프로필을 준비하면 `--config setup.json`으로 바꾸세요. `--scenario`를 생략하면 설정 파일의 `workflows`에 선택한 항목을 모두 실행합니다. `file` 모드는
입력 경로가 어느 시나리오용인지 명확하도록 `--scenario` 하나를 요구한다.

```bash
python3 outbound.py run --config setup.json --home ~/.hermes-outbound \
  --output ./output --vault ./OutboundVault \
  --scenario tender_watch --source-mode file --source-path ./tenders.csv
```

CSV/JSON은 최소 `company`, `title`, `url`을 권장한다. 회사가 없으면 식별 확인
단계에서 차단된다. `source`, `source_id`, `published_at`, `location`, `description`을
제공하면 근거 품질이 높아진다. 채용 파일은 `stack`도 받는다.

## 초안 모드

- `template`: 제품·고객 프로필을 포함한 규칙 기반 초안이다. AI 결과로 표시하지 않는다.
- `hermes`: 이 설치 홈이 소유한 Hermes launcher만 사용한다. 공식 one-shot 계약
  `hermes chat --query-file PATH --oneshot --quiet --format text`를 호출한다.
- `provided`: 외부 AI 또는 사람이 만든 결과를 검증해 가져온다.

provided 파일 계약:

```json
{
  "drafts": {
    "source-id-1": "검토할 초안 본문"
  }
}
```

쓰기 전에 계약만 검사할 수도 있다.

```bash
python3 outbound.py workflow draft-import --input ./drafts.json
```

모든 source record의 초안이 있어야 쓰기를 시작한다. 빈 결과, 12,000자를 넘는 본문,
알 수 없는 형식은 실패한다.

## 산출물과 검토

각 실행은 새 `run-*` ID를 만들고 output에 source envelope과 다음 계약을 저장한다.

- `records`: 정규화된 사실 후보
- `scores`: product/customer 용어 일치, urgency, field coverage. 근거가 없으면 `unknown`
- `sourceEvidence`: source, URL, source ID, 수집 시각, raw SHA-256
- `automatic_send: false`

볼트의 `Inbox/Brief.md`는 최초 생성만 하며 제품, 고객, 캠페인, 언어에서 만든다.
동일 회사의 여러 공고/공고문은 서로 다른 Evidence 노트로 남고 Account의
`evidence_ids`에 누적된다. 새 실행이 과거 evidence를 지우지 않는다.

Review는 사람 소유 파일이다. 승인에는 현재 draft body의 SHA-256이 필요하다.
제품·고객 프로필이나 초안 본문이 바뀌면 해시가 바뀌므로 이전 승인은
`invalidated`가 된다. 실제 발송은 별도 수동 승인 이후에도 이 러너가 수행하지 않는다.
