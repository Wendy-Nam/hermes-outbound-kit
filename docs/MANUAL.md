# 터미널 명령어 매뉴얼

[제품 설정](#profile-tools) · [조사](#lead-tools) · [초안·답장·미팅](#message-tools) · [영업 관리](#manage-tools) · [반복 실행](#files) · [문제 해결](#faq)

`outbound.py`가 있는 폴더에서 실행하세요. Windows에서는 `python3`을 `py -3`으로, 예시의 폴더 경로를 실제 경로로 바꿉니다. 키와 비밀번호는 설정 JSON이나 채팅에 넣지 않습니다. [API 키 등록](SERVICES.md#keys) · [Hermes 스킬과 개인 설정](reference/SKILLS.md)

<a id="profile-tools"></a>

## 제품과 영업 대상 설정하기

`wizard.html`을 브라우저에서 열고 직군 예시 11개 중 하나를 고르거나 **직접 설정**에서 제품과 고객을 입력하세요. **setup.json 생성 및 다운로드**를 눌러 키트 폴더에 저장합니다. 기존 설정을 불러와 수정할 수도 있습니다.

회사 소개 자료에서 설정을 만들거나 발신 메일에서 내 말투를 반영할 수 있습니다.

```sh
python3 outbound.py profile bootstrap --company-url https://company.example.com \
  --competitor-url https://competitor.example.com --brochure ./회사소개서.pptx \
  --output setup.json --insights ./Targeting-Insights.md --sync
python3 outbound.py profile style --mbox ~/Downloads/Sent.mbox --config setup.json --apply
python3 outbound.py profile preview --config setup.json
python3 outbound.py validate --config setup.json
```

소개서는 PPTX, DOCX, PDF, Markdown, 텍스트, HTML, PNG, JPG, WebP를 읽습니다. `profile style --discover`는 로컬 메일 파일을 찾습니다. 발신함 분석은 인사말·문장 길이·맺음말을 추출하고 원문을 저장하지 않습니다. 읽기 전용 IMAP은 `--imap-host` 옵션과 터미널 환경변수 `OUTBOUND_IMAP_USER`, `OUTBOUND_IMAP_PASSWORD`를 사용합니다.

```sh
python3 outbound.py profile dnc --add "기존고객A" --add "경쟁사B"
python3 outbound.py profile ats --add "greeting:company-slug:관심회사"
```

오프라인 연습과 기존 설치 갱신 방법은 [설치 가이드](START.md)에 있습니다.

<a id="lead-tools"></a>

## 자료 수집과 후보 평가

### 국내 민간

`--brief`에 나온 형식으로 AI가 조사 계획을 작성합니다. 채용(`jobs`)과 투자(`funding`)를 함께 조사할 수 있습니다. 원문과 날짜를 확인하고 남길 후보 번호를 `--keep`에 적으세요.

```sh
python3 outbound.py radar --config setup.json --brief
python3 outbound.py radar --config setup.json --strategy ./domestic-plan.json --json > ./domestic.json
python3 outbound.py radar --review ./domestic.json --keep 1 --json > ./domestic-reviewed.json
```

검토한 채용 후보를 저장하려면 [반복 실행의 파일 모드](#files)에 `job_signal`과 `domestic-reviewed.json`을 지정합니다. 국내외를 한 번에 조사할 때는 [대화형 조사 실행](START.md#cli)을 사용합니다.

### 국내 공공

기관명과 공식 사업명을 확인한 뒤 회의록, 업무계획서, 확정예산서, 조달 자료를 대조합니다. 결과가 있으면 원문의 같은 사업과 해당 품목이 일치하는지 확인하세요.

```sh
python3 outbound.py public auto --agency "춘천시" --year 2026 \
  --project "신북 반다비 체육센터 건립" --json --html ./public.html \
  --vault ~/Documents/Hermes-GTM > ./public.json
```

[원문 검색과 수동 보강](PUBLIC-SALES.md)

### 해외

공개 자료를 수집한 뒤 AI에 `overseas discover --review`와 `--keep`으로 후보를 고르게 합니다. 업체 공식 페이지에서 추가 근거를 찾았다면 `--notes notes.json`을 붙입니다. 선택 번호별로 `fit`(검토 의견), `url`(공개 원문), `quote`(검증할 12~220자 인용문)를 적으면 키트가 원문과 대조합니다. [해외 조사 명령과 채널](WORLD.md)

`product-names.json`에 확인한 번역을 넣으세요. 예를 들어 `{"en":"Shopify returns and exchanges app"}`처럼 작성합니다.

```sh
python3 outbound.py overseas --mode distributor --config setup.json \
  --file ./overseas-reviewed.json --locale en --product-names ./product-names.json \
  --vault ~/Documents/Hermes-GTM --json
```

`distributor`는 유통·구축 협력사, `end_user`는 직접 구매 후보입니다. CSV·JSON 목록이나 `--distributor-url`로 공개 업체 디렉터리도 입력할 수 있습니다. `--country`, `--competitor-brand`, `--cert`로 범위를 좁힙니다. 초안은 영어·일본어·독일어·한국어를 지원하며, 제품명이나 발신 정보가 빠지면 `needs_input`이 표시됩니다. 담당자 검색 자료는 `linkedin_handoff`에 있습니다.

### LinkedIn

```sh
python3 outbound.py linkedin xray --config setup.json
python3 outbound.py linkedin run --config setup.json \
  --contacts-file ./sales-nav-export.csv --vault ~/Documents/Hermes-GTM
```

`xray`는 공개 검색식과 Apify 입력 JSON을 만듭니다. `run`은 CSV·Apify JSON에서 읽은 담당자별 노트와 300자 연결 요청, 후속 DM 초안을 `LinkedIn/`에 저장합니다. Apify로 자동 수집하려면 `APIFY_TOKEN`을 등록하고 `--apify-company-actor`, `--apify-people-actor`에 액터 이름을 지정하세요. `--max-companies`, `--max-people`로 수집량을 제한할 수 있습니다.

<a id="message-tools"></a>

## 발송 전 검수 · 답장 분석 · 미팅 · 도메인 점검

### 초안

`setup.json`의 제품과 발신 회사·이름을 확인하세요. 국내 검토 파일로 메일과 LinkedIn 메시지의 JSON·CSV·HTML을 만들 수 있습니다. [후보 CSV용 작성 양식](../pack/skills/cold-outreach-draft/references/profiles/_template.json)

```sh
python3 outbound.py draft generate --profile setup.json --leads ./domestic-reviewed.json \
  --out ./output/first-drafts --copy-guard --html ./output/draft-review.html
python3 outbound.py draft generate --profile setup.json --leads ./public.json \
  --public-source plan --out ./output/inquiry --copy-guard --html ./output/inquiry.html
python3 outbound.py copy sequence --company "예시기업" --title "데이터 엔지니어" --config setup.json
python3 outbound.py copy lint --subject "짧은 확인" --file ./my-draft.txt
```

공공 문의의 원문 유형은 `plan`(업무계획), `minutes`(회의록), `budget`(예산) 중 선택합니다. `copy sequence`는 첫 메일을 포함해 4차까지 작성하고, `copy lint --mode doc`은 제안서 표현과 Markdown 표를 점검합니다.

### 답장과 미팅

```sh
python3 outbound.py replies --input ./replies.csv --sent 300 --campaign "2026-Q2" \
  --apply-suppression --sync-crm --vault ~/Documents/Hermes-GTM
python3 outbound.py meeting prep --company "예시기업" --attendee "김팀장" \
  --company-url https://company.example.com --config setup.json --vault ~/Documents/Hermes-GTM
python3 outbound.py meeting post --company "예시기업" --attendee "김팀장" \
  --notes-file ./meeting-notes.txt --config setup.json --vault ~/Documents/Hermes-GTM
```

답장을 11개 유형으로 분류하고 `GTM/Results.md`와 `GTM/LEARNINGS.md`에 누적합니다. `--apply-suppression`은 수신거부·반송·항의를 연락 금지 목록에 추가합니다. `--sync-crm`은 긍정 답장이 회사명과 카드 한 건에 일치할 때 `소싱됨` 또는 `컨택함`을 `회신옴`으로 바꿉니다. 여러 카드가 일치하면 `crm_sync`를 확인하세요.

영문 미팅 메일은 발신자와 메모를 영어로 입력하세요. 녹음은 `GROQ_API_KEY` 등록 후 `meeting post --audio-file`에 넣거나 `transcribe`로 변환합니다. 발신 도메인은 `health --domain example.com`으로 SPF·DKIM·DMARC·MX를 점검합니다.

<a id="manage-tools"></a>

## 영업 관리

공공 조사나 해외 후보 평가에서 `--vault`에 저장한 노트를 보드에 올립니다. `--source-note`에는 영업 폴더 안의 상대 경로를 넣고, 아래 회사명과 파일명을 실제 결과로 바꾸세요.

```sh
python3 outbound.py crm track --vault ~/Documents/Hermes-GTM --company "예시기업" \
  --source-note "Distributors/Candidates/GB-예시기업.md"
python3 outbound.py crm stage --vault ~/Documents/Hermes-GTM \
  --note 'LinkedIn/예시기업/홍길동.md' --to 컨택함 --mark-sent
python3 outbound.py vault audit --vault ~/Documents/Hermes-GTM
python3 outbound.py briefing --vault ~/Documents/Hermes-GTM --text
```

공공 근거는 `Market Intelligence/Procurement/Public`, 해외 직접 구매 후보는 `Overseas-B2B/Candidates`에 있습니다. `crm track`이 돌려준 `note` 경로는 `crm stage --note`에 쓸 수 있습니다. **실제 발송을 마쳤을 때만** `--mark-sent`를 붙이세요. `crm knowledge --config setup.json --vault 영업폴더`는 영업 기준 노트를 만듭니다.

공공·해외·미팅 노트가 달라지면 기존 파일을 보존하고 `Updates`에 새 결과를 저장합니다. 조직 카드의 메모와 단계는 다시 등록해도 유지됩니다. [Obsidian에서 열기](OBSIDIAN.md#open)

<a id="files"></a>

## 정해진 소스를 반복 수집하기

```sh
python3 outbound.py run --config setup.example.json --home ~/.hermes-outbound \
  --output ./output --vault ./OutboundVault --source-mode sample --draft-mode template
python3 outbound.py run --config setup.json --home ~/.hermes-outbound \
  --output ./output --vault ./OutboundVault --scenario tender_watch \
  --source-mode file --source-path ./tenders.csv
```

| `--scenario` | 읽는 자료 |
|---|---|
| `job_signal` | 원티드·사람인·잡코리아·점핏과 Greenhouse·Lever·Ashby·Greeting 공개 채용 |
| `funding_signal` | 플래텀·벤처스퀘어 투자 기사와 원티드 채용 |
| `tender_watch` | 나라장터 OpenAPI 또는 공식 내보내기 파일 |
| `overseas_partner` | 지정 RSS·Atom 또는 글로벌 ATS의 Korea·APAC 공고 |

`--source-mode live`는 공개 원문을 조회합니다. `--scenario` 생략 시 설정의 `workflows`를 실행합니다. `file`은 시나리오 한 개와 CSV·JSON 경로가 필요합니다. 입력에 `company`, `title`, `url`을 넣으세요. `source`, `source_id`, `published_at`, `location`, `description`과 채용의 `stack`도 읽습니다. `--export-csv`로 엑셀용 결과를 지정할 수 있습니다.

- 초안 모드는 `template`(규칙 기반), `hermes`(설치한 Hermes로 1회 실행), `provided`(외부 초안)입니다. `provided`는 모든 원본 ID의 초안이 담긴 `{"drafts":{"source-id-1":"검토할 본문"}}`을 씁니다. `workflow draft-import --input ./drafts.json`으로 형식을 확인하세요. 빈 본문과 12,000자를 넘는 본문은 거절합니다.
- 실행별 `run-*`에 원문 정보, 정규화 결과, 점수, 검토 대상과 상태를 저장합니다. 동일 회사의 여러 원문은 각기 별도 근거로 남습니다. 초안이 바뀌면 이전 승인은 해제됩니다.
- 나라장터 차분 감시는 `g2b --keywords "체육센터" --stages order_plan,prespec,bid_notice --vault 영업폴더 --initialize`로 기준선을 만들고 이후 `--initialize`를 빼고 실행합니다. `DATA_GO_KR_API_KEY`가 필요하며, `--context-keywords`로 범위를 좁힐 수 있습니다.
- 공공데이터포털 목록을 조회하려면 `lens search`에 자료 이름, `lens columns`에 필요한 열, `lens plan-data`에 조사 목적을 입력합니다. 경쟁사 공개 페이지·RSS 변화는 `intel --url`, `--rss`, `--competitor`, `--vault`로 확인합니다.
- 주기적으로 실행할 때는 먼저 수동 실행을 확인하고, 예약을 적용할 때 `operations install --config setup.json --apply --verify`를 사용합니다. [예약 운영 참고](reference/OPERATIONS.md)

<a id="faq"></a>

## 문제 해결

| 상황 | 확인할 것 |
|---|---|
| 일부 채용 사이트가 차단되거나 응답이 바뀜 | `jobs_partial_ok: true`로 성공한 사이트 결과를 유지합니다. 별도로 받은 CSV가 있다면 `file` 모드로 가져옵니다. |
| 회사 홈페이지나 이미지 공고가 비어 있음 | 웹 렌더링은 Crawl4AI·Playwright 또는 Firecrawl을 지원합니다. 이미지 공고는 Tesseract를 먼저 쓰고 설정한 Vision API로 다시 시도합니다. 둘 다 없으면 원본 이미지 주소를 남깁니다. [추가 도구](SERVICES.md#tools) |
| 선택 채점 서비스가 없거나 실패함 | 규칙 기반 채점을 사용합니다. Jev를 쓰려면 `TYPESAFE_API_KEY` 또는 `JEV_API_KEY`와 `jev_enabled: true`가 필요합니다. |
