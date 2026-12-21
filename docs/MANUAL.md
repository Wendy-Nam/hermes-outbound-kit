# 터미널 명령어 매뉴얼

[제품 설정](#profile-tools) · [자료 수집](#lead-tools) · [초안·답장·미팅](#message-tools) · [영업 관리](#manage-tools) · [파일 형식과 반복 수집](#files) · [문제 해결](#faq) · [스킬과 데이터 처리](reference/SKILLS.md)

[키트 폴더에서 터미널을 열고](START.md#python-확인) 실행하세요. Windows에서는 `python3`을 `py -3`으로, `~/.hermes-outbound`를 실제 설치 경로로 바꾸세요.

<a id="profile-tools"></a>

## 제품과 영업 대상 설정하기

가장 편한 방법 하나를 골라 `setup.json`을 만드세요.

### 방법 1. 브라우저에서 클릭해서 만들기 (`wizard.html`)
1. 키트 폴더의 `wizard.html`을 더블클릭해 브라우저로 엽니다.
2. 직군 프리셋 11개 중 하나를 고르거나 **직접 설정**으로 시작합니다.
   - `b2b-saas` (B2B SaaS · AI/데이터)
   - `hr-recruiting` (HR · 채용 · 교육 · 복지)
   - `manufacturing-smartfactory` (제조 · 스마트팩토리 · 장비)
   - `marketing-commerce` (마케팅 · 커머스 · 에이전시)
   - `logistics-trade` (물류 · 수출입 · SCM · 무역)
   - `cloud-security-it` (클라우드 · 보안 · IT 인프라)
   - `fintech-finance` (핀테크 · 재무/회계 · 법인금융)
   - `public-b2g` (공공조달 B2G · 정부지원)
   - `overseas-b2b-direct` (해외 B2B 엔드유저 직접 영업)
   - `overseas-distributor` (해외 대리점 · 총판 · 수입상 개척)
   - `freelance-ai-instructor` (프리랜서 AI 강사 · 컨설턴트)
3. 회사 소개글이나 평소 보낸 영업 메일이 있다면 Step 1 안의 **"붙여넣기 → 자동 세팅"**을 눌러 자동 입력합니다.
4. 맨 아래 **`setup.json 생성 및 다운로드`**를 눌러 키트 폴더에 저장합니다.

### 방법 2. 우리 회사 브로셔 + 자사/경쟁사 홈페이지로 자동 세팅
```sh
python3 outbound.py profile bootstrap \
  --company-url https://company.example.com \
  --competitor-url https://competitor.example.com \
  --brochure ./회사소개서.pptx \
  --output setup.json \
  --insights ./Targeting-Insights.md \
  --sync
```
- **지원 브로셔 형식**: `.pptx`, `.docx`, `.pdf`, `.md`, `.txt`, `.html` + **이미지 브로셔(`.png`, `.jpg`, `.jpeg`, `.webp`)**
- **JS/SPA 웹사이트 지원**: 자사/경쟁사 홈페이지가 React/Next 등 클라이언트 렌더링 페이지인 경우, `~/.hermes-outbound/.env`에 `FIRECRAWL_API_KEY`가 있으면 무료 로컬 렌더링을 먼저 시도하고 필요하면 설정된 Firecrawl로 내용을 추출합니다.
- 자동으로 추천 직군 프리셋, 핵심 키워드, 기술스택, 경쟁사 차별화 포인트, 경쟁사 연락금지(DNC) 목록까지 뽑아 `Targeting-Insights.md`와 `setup.json`에 정리합니다.

### 방법 3. 내 개인 발신메일함으로 내 말투 학습시키기 (개인정보 미저장)
평소 내가 쓰는 인사말, 문단 호흡, 하십시오체/해요체 비율, CTA 스타일을 추출합니다. 고객 이메일·전화번호 등은 모두 익명화하며 원문 메일은 저장하지 않습니다.

```sh
# 1) 내 PC에 있는 Thunderbird / Apple Mail / 다운로드 .mbox/.eml 자동 찾기
python3 outbound.py profile style --discover

# 2) 발신함 파일 분석 후 적용 (Gmail Takeout .mbox, .eml 폴더, 텍스트/CSV 지원)
python3 outbound.py profile style --mbox ~/Downloads/Sent.mbox --config setup.json --apply
```
읽기 전용 IMAP(Gmail/Naver 등)을 쓸 때는 터미널 환경변수(`OUTBOUND_IMAP_USER`, `OUTBOUND_IMAP_PASSWORD`)를 지정한 뒤 `--imap-host imap.gmail.com`을 사용합니다.

---

### 오프라인 설정과 미리 보기

먼저 외부 로그인이나 비용 없이 오프라인으로 설치와 결과물 흐름을 확인합니다.

```sh
# 영업 스킬 설치와 연습용 결과 폴더 생성
python3 outbound.py setup --config setup.json --offline --no-launch
```

초안 스타일만 빠르게 보고 싶을 때:
```sh
python3 outbound.py profile preview --config setup.json
```

---

<a id="lead-tools"></a>

## 자료 수집과 후보 평가

| 조사 범위 | 명령과 결과 읽는 법 |
|---|---|
| 국내와 해외를 함께 조사 | [로그인한 AI로 시작하기](START.md#cli) |
| 국내 기업과 기관의 공개 자료 | [국내 조사 옵션과 한계](reference/RADAR.md#commands) |
| 지자체 사업과 예산 | [회의록 검색, 계획서·예산서 대조](PUBLIC-SALES.md) |
| 해외 고객과 현지 파트너 | [해외 14개 조사 경로](WORLD.md) |
| CSV로 반복 수집 | [입력 항목과 저장 결과](#files) |

### A. 국내 채용 공고 · 투자 뉴스 · 나라장터(G2B)

AI가 국내 조사 계획에 채용(`jobs`)과 투자(`funding`)를 함께 넣을 수 있습니다. `radar --brief`로 계획 형식을 읽고 AI에 `domestic-plan.json`을 작성해 달라고 요청하세요. 수집한 자료의 원문과 마감일을 확인한 뒤 남길 번호를 `--keep`에 적으세요. 아래 예시는 조사 결과에서 1번을 남깁니다.

```sh
python3 outbound.py radar --config setup.json --brief
python3 outbound.py radar --config setup.json --strategy ./domestic-plan.json --json > ./domestic.json
python3 outbound.py radar --review ./domestic.json --keep 1 --json > ./domestic-reviewed.json
```

검토한 채용 후보를 회사별 영업 현황에 저장할 때는 같은 결과 파일을 사용하세요.

```sh
python3 outbound.py run --config setup.json --scenario job_signal --source-mode file \
  --source-path ./domestic-reviewed.json --home ~/.hermes-outbound \
  --output ./output --vault ~/Documents/Hermes-GTM
```

채널을 따로 실행할 수도 있습니다.

```sh
# 채용 공고 (원티드·사람인·잡코리아·점핏·ATS 멀티 보드 + 중복 병합)
python3 outbound.py run --config setup.json --scenario job_signal --source-mode live \
  --home ~/.hermes-outbound --output ./output --vault ~/Documents/Hermes-GTM

# 투자 유치 기업 + 원티드 채용 현황 자동 보강
python3 outbound.py run --config setup.json --scenario funding_signal --source-mode live \
  --home ~/.hermes-outbound --output ./output --vault ~/Documents/Hermes-GTM

# 나라장터(G2B) 입찰공고 (~/.hermes-outbound/.env에 DATA_GO_KR_API_KEY 필요)
python3 outbound.py run --config setup.json --scenario tender_watch --source-mode live \
  --home ~/.hermes-outbound --output ./output --vault ~/Documents/Hermes-GTM

# 결과를 엑셀용 CSV로도 같이 뽑고 싶을 때 (수식 주입 방지 적용)
python3 outbound.py run --config setup.json --source-mode live --export-csv ./leads.csv \
  --home ~/.hermes-outbound --output ./output --vault ~/Documents/Hermes-GTM
```

연락 금지 회사(기존 고객·경쟁사)나 관심 회사 ATS 보드 관리:
```sh
python3 outbound.py profile dnc --add "기존고객A" --add "경쟁사B"
python3 outbound.py profile ats --add "greeting:company-slug:관심회사"
```

> **이미지 채용공고(사람인·잡코리아) 인식 안내**
> 텍스트 대신 통이미지로 올라온 채용공고는 `src/core/web_extract.py`와 `sources.enrich_image_job()`을 통해
> 1) 로컬 무료 `tesseract`(`kor+eng`) → 2) `.env`의 `OPENAI_API_KEY`/`OPENROUTER_API_KEY` Vision API 순으로 자동 텍스트 추출을 시도합니다. 둘 다 없으면 이미지 URL을 그대로 보존하고 텍스트를 지어내지 않습니다.

### B. LinkedIn 아웃바운드 (ICP → Apify 소싱 또는 Sales Nav CSV → 워밍업/DM)
1. 먼저 ICP 기반 Boolean X-Ray 검색 쿼리와 Apify 입력 JSON을 확인합니다:
   ```sh
   python3 outbound.py linkedin xray --config setup.json
   ```
2. **Apify 공식 API로 LinkedIn 회사 → 의사결정자 소싱** (`~/.hermes-outbound/.env`에 `APIFY_TOKEN` 설정 필요):
   ```sh
   python3 outbound.py linkedin run \
     --config setup.json --home ~/.hermes-outbound --vault ~/Documents/Hermes-GTM \
     --apify-company-actor <owner/company-actor> \
     --apify-people-actor <owner/people-actor> \
     --max-companies 20 --max-people 40
   ```
3. 또는 **Sales Navigator CSV / Apify JSON 파일**로 바로 실행:
   ```sh
   python3 outbound.py linkedin run \
     --config setup.json --home ~/.hermes-outbound --vault ~/Documents/Hermes-GTM \
     --contacts-file ./sales-nav-export.csv
   ```
결과는 Obsidian `LinkedIn/Queue.md`와 담당자별 노트(3~6일 워밍업 체크리스트 + 300자 제한 검증된 연결 요청 + 1촌 DM + 팔로업)로 저장됩니다.

### C. 해외 업체 목록과 대리점 평가

AI에 `overseas discover --review`와 `--keep`으로 선택한 업체를 `overseas-reviewed.json`으로 저장해 달라고 요청하세요. `--mode distributor`는 제휴사와 유통사를, `--mode end_user`는 직접 구매 후보를 가져옵니다.

구축사 홈페이지에서 추가 근거를 찾으면 검토 명령에 `--notes notes.json`을 붙이세요. 선택한 번호를 키로, 각 값에 `fit`(검토 의견), `url`(공개 원문), `quote`(원문에 있는 12~220자의 짧은 구절)를 넣습니다. 키트가 해당 페이지를 읽고 인용문이 일치하는지 확인합니다.

영어 초안이 필요하다면 아래 형식으로 번역을 확인한 제품명을 `product-names.json`에 저장하세요.

```json
{"en": "Shopify returns and exchanges app"}
```

```sh
python3 outbound.py overseas --mode distributor --config setup.json \
  --file ./overseas-reviewed.json --locale en --product-names ./product-names.json --json
```

선택한 언어의 제품명이나 발신 정보가 빠지면 결과에 `needs_input`이 표시됩니다. 필요한 정보를 채운 뒤 다시 실행하세요.

기존 CSV·JSON 목록이나 공개 대리점 목록 주소도 사용할 수 있습니다.

```sh
# 1) 해외 B2B 엔드유저 직접 영업 (미국·독일·일본 등 최종 고객사 발굴 + 현지 언어 초안)
python3 outbound.py overseas --mode end_user \
  --config setup.json --file ./overseas-targets.csv \
  --country US --country DE --country JP \
  --vault ~/Documents/Hermes-GTM

# 2) 해외 대리점·총판·수입상 발굴 (경쟁사 Where-to-Buy/Distributors 페이지 또는 전시회 참가사 CSV)
#    SPA(JS 렌더링) 페이지라도 FIRECRAWL_API_KEY가 있으면 자동 렌더링 fallback
python3 outbound.py overseas --mode distributor \
  --config setup.json \
  --distributor-url https://competitor.example.com/distributors \
  --country DE --country JP --competitor-brand "CompBrand" --cert CE \
  --vault ~/Documents/Hermes-GTM
```
- 국가 코드에 맞춰 **영어(`en`)·일본어(`ja`)·독일어(`de`)·한국어(`ko`)** 초안을 생성합니다. 번역과 제안 조건은 직접 대조하세요.
- 결과의 `linkedin_handoff` 값이 비어 있으면 담당자 검색을 따로 요청하세요.

---

<a id="message-tools"></a>

## 발송 전 검수 · 답장 분석 · 미팅 · 도메인 점검

### 공공 사업의 담당 부서에 문의하기

`public auto --json`으로 저장한 파일에서 기관과 사업명이 일치하는 원문을 확인하세요. 업무계획은 `plan`, 회의록은 `minutes`, 예산은 `budget`을 선택합니다. 아래 명령은 사업명을 근거로 담당자에게 문의하는 한국어 초안을 만듭니다.

```sh
python3 outbound.py draft generate --profile setup.json --leads ./public.json \
  --public-source plan --copy-guard --out ./output/inquiry --html ./output/inquiry.html
```

### 검토한 국내 후보의 한국어 메일과 LinkedIn 메시지 작성

`setup.json`에 조사와 같은 제품 및 발신 회사와 발신자 이름을 넣으세요. 검토를 마친 국내 조사 결과를 넘기면 초안 JSON·CSV와 근거 링크를 확인할 HTML이 생성됩니다.

```sh
python3 outbound.py draft generate --profile setup.json --leads ./domestic-reviewed.json \
  --out ./output/first-drafts --copy-guard --html ./output/draft-review.html
```

후보 CSV와 [별도 작성 양식](../pack/skills/cold-outreach-draft/references/profiles/_template.json)도 사용할 수 있습니다.

### 첫 메일과 후속 연락 3회 작성 및 문구 점검
```sh
# 1~4차 시퀀스 생성 (각 회차별 스팸/분량 점수 자동 표시)
python3 outbound.py copy sequence --company "예시기업" --title "데이터 엔지니어" --config setup.json

# 내가 직접 쓴 메일 초안 검수 (스팸어·과장/훈수 표현·미치환 변수·길이 체크)
python3 outbound.py copy lint --subject "짧은 확인" --file ./my-draft.txt
```

### 답장 11라벨 분류 · 긍정 회신율 · 수신거부 자동 차단
```sh
python3 outbound.py replies \
  --input ./replies.csv --sent 300 --campaign "2026-Q2" \
  --apply-suppression --home ~/.hermes-outbound --vault ~/Documents/Hermes-GTM
```
- `관심 / 자료요청 / 담당자소개 / 질문 / 시기아님 / 부적합 / 항의 / 수신거부 / 부재중 / 바운스 / 기타`로 자동 분류합니다.
- `--apply-suppression`을 추가하면 수신 거부, 반송, 항의 대상을 연락 금지 목록에 등록합니다.
- 결과는 `GTM/Results.md`와 `GTM/LEARNINGS.md`에 누적됩니다.
- `--sync-crm`과 `--vault`를 지정하면 명확한 긍정 답장의 회사명과 담당자 노트 한 건이 일치할 때 `소싱됨`·`컨택함`을 `회신옴`으로 바꿉니다. 여러 노트가 일치하면 `crm_sync` 결과를 보고 직접 확인하세요. 미팅 예약 이후 단계와 발송 횟수는 유지됩니다.

### 미팅 전 1장 브리핑 · 미팅 후 팔로업 · 발신 도메인 헬스체크

초안 언어가 영어라면 발신자와 미팅 메모도 영어로 확인해 주세요. `meeting post`는 메모의 문장을 후속 메일에 옮깁니다. 담당자와 기한이 맞는지 원문과 대조하세요.

```sh
# 미팅 전 1장 브리핑 (볼트 근거 + 회사 홈페이지 요약 + 핵심 질문 3개)
python3 outbound.py meeting prep --company "알파데이터" --attendee "김팀장" \
  --company-url https://company.example.com --vault ~/Documents/Hermes-GTM

# 미팅 메모 -> 합의된 다음 단계 & 담백한 리캡 메일 초안
python3 outbound.py meeting post --company "알파데이터" --attendee "김팀장" \
  --notes-file ./meeting-notes.txt --vault ~/Documents/Hermes-GTM

# 또는 Plaud·스마트폰 미팅 녹음(.mp3/.m4a/.wav)을 무료 Groq Whisper로 자동 전사 -> 리캡 초안까지 한 번에
# (먼저 `python3 outbound.py env set --key GROQ_API_KEY` 등록)
python3 outbound.py meeting post --company "알파데이터" --attendee "김팀장" \
  --audio-file ./meeting.mp3 --vault ~/Documents/Hermes-GTM

# 단독 음성 전사만 필요할 때
python3 outbound.py transcribe ./meeting.mp3 --output ./transcript.txt

# 콜드메일 발송 전 도메인 SPF / DKIM / DMARC / MX 점검
python3 outbound.py health --domain example.com
```

---

<a id="manage-tools"></a>

## 영업 관리

추가 서비스를 쓸 때는 [키 등록 방법](SERVICES.md#keys)을 확인하세요.

### 담당자 없이 기관이나 회사를 보드에 등록하기

공공 조사나 해외 업체 평가 때 `--vault`로 저장한 노트를 선택합니다. 아래 회사명과 파일명은 실제 결과에 맞게 바꾸세요. `--source-note`에는 영업 폴더 기준의 상대 경로를 넣습니다.

```sh
python3 outbound.py crm track --vault ~/Documents/Hermes-GTM --company "예시기업" \
  --source-note "Distributors/Candidates/GB-예시기업.md"
```

공공 사업 노트는 `Market Intelligence/Procurement/Public`, 해외 직접 구매 후보는 `Overseas-B2B/Candidates`에 있습니다. 공공 사업·해외 후보·미팅 노트를 다시 만들 때 기존 내용과 다르면 원래 파일을 보존하고 해당 폴더의 `Updates`에 새 결과를 씁니다. 해외 후보의 `Updates`는 `Candidates` 옆에 있습니다. 반환된 `note` 경로를 `crm stage --note`에 쓰세요. 조직 카드에 직접 메모한 내용과 단계는 재등록해도 남습니다.

### 영업 단계 변경과 노트 점검
- LinkedIn 소싱 시 개인 리드는 `LinkedIn/{회사명}/{이름}.md`에 저장되며, **초안 작성(`메시지상태: 미발송`, `연락횟수: 0`)과 실제 발송 이력이 엄격히 분리**됩니다.
- 공개 게시물이 없으면 상대 성향·문체를 추측하지 않고 사실 근거만 기록합니다.
```sh
# 1) 쉬운 한국어 영업 포지셔닝 · 경쟁사 판단 · 기록 기준 문서 4종 생성
python3 outbound.py crm knowledge --config setup.json --vault ~/Documents/Hermes-GTM

# 2) 실제 발송을 마친 뒤 영업 노트 폴더 기준 경로로 단계 변경
python3 outbound.py crm stage --vault ~/Documents/Hermes-GTM \
  --note 'LinkedIn/예시기업/홍길동.md' --to 컨택함 --mark-sent

# 3) 볼트 무결성 전체 감사 (YAML 오류 · 보드 불일치 · 중복 URL/ID · 깨진 위키링크 · 표 열 깨짐 · 예시 리드 혼입)
python3 outbound.py vault audit --vault ~/Documents/Hermes-GTM
```

같은 영업 노트 폴더에 `GTM/Pipeline.md`가 있으면 CRM 보드를 갱신할 때 회사별 영업 현황 링크가 생깁니다.

### 나라장터 변경 감시와 공공데이터 렌즈
발주계획(초기 선제 신호)과 실제 입찰공고를 구분하고, 카페/편의시설 같은 잡음 오탐을 자동 제외합니다. 또한 **API 키 없이** 공공데이터포털 9.6만 개 목록에서 영업 타깃팅에 쓸 공공데이터셋과 활용 계획(`DRAFT`)을 바로 찾을 수 있습니다(`X-Datanav-No-Log: 1` 자동 적용).
```sh
# 1) 공공데이터 렌즈(Public Data Lens)로 내 영업 목적에 맞는 공공데이터 활용 계획 초안 생성 (API 키 불필요)
python3 outbound.py lens plan-data "제조 스마트팩토리 잠재고객 발굴을 위해 공장등록·산업단지 공공데이터 결합 계획"
python3 outbound.py lens search "공장등록" --limit 10
python3 outbound.py lens columns "회사명,업종,소재지" --query "제조"

# 2) 나라장터 초기 기준선 저장 (--initialize, DATA_GO_KR_API_KEY 필요)
python3 outbound.py g2b --keywords "의료후송,의료지원,비상대피" \
  --stages order_plan,prespec,bid_notice --context-keywords "해외,파견,귀환" \
  --initialize --vault ~/Documents/Hermes-GTM

# 3) 이후 매일 실행: 신규·변경 항목만 추출해 원장 갱신
python3 outbound.py g2b --keywords "의료후송,의료지원,비상대피" \
  --stages order_plan,prespec,bid_notice --context-keywords "해외,파견,귀환" \
  --vault ~/Documents/Hermes-GTM
```

### 경쟁사 조사, 문서 점검, 일일 브리핑
```sh
# 경쟁사 공개 RSS / 사례 페이지(Crawl4AI JS 렌더링 자동 폴백) -> 신규 차분 & 비슷한 타깃 큐 생성
python3 outbound.py intel --rss https://competitor.example.com/feed.xml \
  --url https://competitor.example.com/case-studies --competitor "GlobalCorp" --vault ~/Documents/Hermes-GTM

# 영업 전략 문서·제안서의 어려운 컨설팅 표현 & 마크다운 표 열 깨짐 자동 감사
python3 outbound.py copy lint --mode doc --file ~/Documents/Hermes-GTM/Knowledge/영업\ 포지셔닝.md

# 오늘 현황 · 미발송 초안 · G2B · 경쟁사 신호 · 볼트 감사 데일리 브리핑
python3 outbound.py briefing --vault ~/Documents/Hermes-GTM --text

# 예약 실행 등록 직후 즉시 수동 검증까지 함께 실행
python3 outbound.py operations install --config setup.json --apply --verify
```

---

<a id="files"></a>

## 정해진 소스를 반복 수집하기

`python3 outbound.py run`은 선택한 소스를 읽고 근거, 보수적 점수, 초안, Obsidian 검토 노트를 만듭니다. 아래는 이 명령에서 쓰는 시나리오와 입출력 규격입니다.

### 시나리오

| 실행 옵션과 설정값 | 결과 유형과 수집 범위 |
|---|---|
| `job_signal`<br>기존 설정 `jobs` | `job_posting`<br>원티드(상세 JD)·사람인·잡코리아·점핏·Greenhouse/Lever/Ashby/Greeting 멀티 보드 + 중복 병합 |
| `funding_signal`<br>기존 설정 `funding` | `funding_signal`<br>Platum·VentureSquare 공개 WordPress API + 원티드 채용 현황 자동 보강 |
| `tender_watch`<br>기존 설정 `tenders` | `procurement`<br>나라장터(G2B) 공공데이터 OpenAPI(`DATA_GO_KR_API_KEY`) 또는 공식 export `file` 모드 (3단계 차분 감시는 `outbound.py g2b`) |
| `overseas_partner`<br>기존 설정 `overseas` | `overseas_partner`<br>지정 공개 RSS/Atom 피드 또는 글로벌 ATS Korea/APAC 공고, 또는 `file` 모드 (`outbound.py overseas`) |

지원하지 않거나 키가 없는 live 모드는 빈 성공으로 위장하지 않고 명확한 오류/안내를 반환합니다.
접근 차단(401/403/429), 응답 형식 변경도 `empty`와 구분되며 로그인/CAPTCHA 우회는 하지 않습니다.
선택 옵션으로 `TYPESAFE_API_KEY`(또는 `JEV_API_KEY`)와 `"jev_enabled": true`를 켜면 대량 계정 사전 필터링·적합/긴급 채점·초안 과장/환각 검수를 고속 처리하고, 미설정/실패 시 로컬 규칙 채점(`account_score.py`)으로 자동 폴백합니다.

### 오프라인 샘플부터 실행하기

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

### 초안 모드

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

### 산출물과 검토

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

<a id="faq"></a>

## 문제 해결

- **일부 채용 사이트가 `blocked(403/429)`로 뜹니다.**
  - 클라우드 서버 IP나 과도한 요청은 사이트에서 차단할 수 있습니다. `jobs_partial_ok: true`가 켜져 있으면 성공한 보드 결과만 안전하게 유지합니다. 로그인/CAPTCHA 우회는 하지 않으며, 필요 시 CSV `file` 모드로 가져올 수 있습니다.
- **React/Next로 만든 회사 홈페이지가 빈 내용으로 나옵니다. 유료 Firecrawl이 꼭 필요한가요?**
  - 아닙니다! **무료 오픈소스 Crawl4AI**(`pip install crawl4ai && crawl4ai-setup` 또는 로컬 Docker `CRAWL4AI_BASE_URL=http://127.0.0.1:11235`)나 로컬 **Playwright**가 설치되어 있으면 유료 키 없이 1순위로 자동 사용합니다. `FIRECRAWL_API_KEY`는 로컬 브라우저 설치가 번거로울 때만 쓰는 선택 옵션입니다.
- **이미 수정한 Obsidian 노트가 덮어씌워질까 봐 걱정됩니다.**
  - `GTM/Accounts/`의 `status`와 `## 사람 메모`, `Review/` 노트, 그리고 이미 연락이 시작된 `LinkedIn/` 리드 노트는 사람 소유 영역으로 보호되어 재실행해도 덮어쓰지 않습니다.
- **설정을 잘못 건드렸거나 다시 확인하고 싶습니다.**
  - `python3 outbound.py validate --config setup.json`으로 설정 오류를 바로 확인할 수 있고, `wizard.html` 왼쪽의 **"기존 setup.json 불러오기"** 버튼으로 불러와 고칠 수 있습니다.
