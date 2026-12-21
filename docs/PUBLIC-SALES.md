# 지자체의 구매 수요를 확인하는 법

공공영업에서 먼저 볼 질문은 **이 기관이 왜 이 일을 하려는지, 지금 무엇을 확인해야 하는지**입니다. 헤르메스가 같은 기관의 사업 한 건을 네 자료에서 대조합니다. 결과는 검토용입니다. 연락처를 모으거나 입찰·발송을 실행하지 않습니다.

## 먼저 예시 열기

[가상 사례 보고서](../samples/public/demo.html)를 브라우저에서 여세요. 해솔시는 상담원이 직접 민원을 분류해 담당 부서 배정이 늦어지는 문제를 겪습니다.

| 자료 | 이 사업에서 읽을 내용 | 다음 판단 |
|---|---|---|
| 지방의회 회의록 | 담당 부서에서 시스템 도입비 2억 원을 요청했습니다. | 의원이 물은 분류 오류 수정 방법을 확인합니다. |
| 업무계획서 | 상반기에 3개 부서에서 먼저 운영합니다. | 직원이 잘못된 추천을 수정하는 과정을 시연할 수 있습니다. |
| 확정예산서 | 해당 사업에 1억 5천만 원이 편성됐습니다. | 요청액과 5천만 원 차이가 납니다. 범위 변경 여부를 확인합니다. |
| 나라장터 | 공고 금액은 1억 4,500만 원입니다. 3월 19일 16시에 마감하며 공동수급을 허용하지 않습니다. | 최신 공고와 첨부파일에서 단독 참가 자격과 실적 요건을 검토합니다. |

모든 기관·금액·기한은 실습용입니다. 설치 폴더에서 Python 3.11 이상으로 같은 결과를 만들 수 있습니다.

```sh
python3 outbound.py public demo --html demo.html
```

[AI에 요청할 문장 보기](README.md#public)

키트의 `korean-public-research` 스킬은 기관명과 사업명을 좁힌 뒤 아래 자동 조사를 실행합니다. 자동 검색에서 빠진 의회·계획·예산 자료와 분할 발주 공고는 웹 검색이 가능한 에이전트가 직접 찾습니다.

## 원문 주소 없이 시작하기

```sh
python3 outbound.py public auto --agency 춘천시 --year 2026 --project "신북 반다비 체육센터 건립" --html review.html
python3 outbound.py public auto --agency 서울특별시 --year 2026 --project "아이 키우기 좋은 기업 지원" --keyword "워라밸 포인트제" --html seoul.html
```

`--keyword`는 회의록 검색을 돕는 선택 항목입니다. `--vault`를 붙이면 같은 볼트의 나라장터 기록과 대조하고 브리핑용 노트를 저장합니다. `--json`으로 확인한 주소, 쪽수, 표 단위, 숫자 열과 증감 내역을 받습니다. 실시간 자동 조사는 현재 공개된 자료를 읽습니다. 회계연도는 문서의 대상 연도입니다.

### 실제 실행에서 확인한 것

| 사례 | 자료 대조 결과 |
|---|---|
| 춘천시 신북 반다비 체육센터 | [업무계획](https://www.chuncheon.go.kr/cityhall/administrative-info/municipal-info/chuncheon-major-administration/major-plan/) PDF 21쪽의 132억 원은 2023~2027년 총액입니다. [예산서](https://www.chuncheon.go.kr/cityhall/administrative-info/housekeeping/budget-statement/2026/)의 2026년 본예산 28억 원은 1차 추경에 38억 원, 2차 추경에 51억 원이 됐습니다. [회의록](https://clik.nanet.go.kr/minutes/viewer.do?collection=minutes&DOCID=CLIKR1793261055063733)의 13억 원은 2차 증액분과 일치합니다. |
| 서울특별시 아이 키우기 좋은 기업 지원 | [여성가족실 계획서](https://news.seoul.go.kr/welfare/archives/577554) PDF 21쪽의 928백만 원은 [세출예산서](https://news.seoul.go.kr/gov/archives/574426) 여성가족실 PDF 6쪽의 928,105천 원을 백만 원 단위로 반올림한 금액과 일치합니다. 추경에서 같은 이름을 찾지 못했으므로 본예산으로 표시합니다. |

춘천시의 [보일러 공고 PDF](https://www.g2b.go.kr/pn/pnp/pnpe/UntyAtchFile/downloadFile.do?bidPbancNo=R26BK01625195&bidPbancOrd=000&fileSeq=2&fileType=&prcmBsneSeCd=01)는 에이전트가 별도로 웹 검색한 사례입니다. 에이전트가 `--notice`로 원문 주소를 전달하면 기관·공고일·건명·금액·마감일을 검증합니다. 해당 공고의 기초금액 86,069,000원은 보일러 구매·설치 범위만 포함합니다. 공고 제출 기한은 2026년 7월 15일 10시였습니다.

### 어디까지 자동으로 확인하나요?

- 서울특별시·춘천시·군산시는 연도별 공개 목록에서 해당 연도 첨부파일을 찾습니다. 그 외 기관은 네이버에 기관명·연도·문서 종류를 전송해 공식 사이트 후보를 찾습니다. 지방의정포털에는 공개 사업명과 기관명, 선택한 검색어를 보냅니다. 비공개 키워드는 사용하지 마세요.
- 같은 기관의 공개 목록과 연결된 HTTPS `go.kr` 문서를 대상으로 합니다. 사업명과 연도, 예산서의 열 순서, 단위와 증감 산식을 확인합니다. 본예산과 추경 이력이 맞지 않으면 재검토로 남깁니다. 공식 예산서 게시본 기준이며 간주처리·전용·실집행 등은 별도 확인 대상입니다.
- 검색 범위는 회의록 첫 페이지 최대 3회, 계획 PDF 6개, 본예산 PDF 9개, 추경 최대 5회에 회차별 PDF 12개입니다. 같은 이름이 확인 범위의 다른 파일에도 있으면 ‘복수 후보’로 남깁니다. 일치한 파일을 찾은 경우 우선순위 상위 3개 파일까지만 중복을 확인하므로 다른 부서에 같은 이름의 사업이 있을 수 있습니다. PDF는 Poppler의 `pdftotext`를 사용합니다. 16MB 초과, 스캔, 한글 전용 문서, 동적 첨부, 표 양식 차이와 기관별 공개 방식 때문에 미확인으로 남을 수 있습니다. 검색 실패는 예산이 없다는 뜻이 아닙니다.
- `public check`는 기존과 같이 명시한 원문과 파일만 검토합니다. `public auto`도 이미 확인한 원문이 있다면 해당 자료만 직접 지정할 수 있습니다. 자동 조사에서는 예산 행을 수동 입력할 필요가 없습니다.

## 직접 조사하기

### 1. 회의록에서 단서 찾기

```sh
python3 outbound.py public search 전산장비 --limit 5
```

[국회도서관 지방의정포털](https://clik.nanet.go.kr/) 첫 검색 페이지에서 최대 10건을 열어 날짜와 검색어를 대조합니다. 검색어가 포털로 전송되므로 공개 가능한 단어만 쓰세요. 첨부된 발언의 앞뒤와 답변자를 원문에서 확인하세요. 검색되지 않은 사업도 있을 수 있습니다.

### 2. 사업별로 조사 시작하기

검색 결과에서 기관과 사업을 고릅니다. 아래 예시는 [원주시의회 회의록](https://clik.nanet.go.kr/minutes/viewer.do?collection=minutes&DOCID=CLIKR1797528256359885)의 시청 로비도서관 전산장비 언급을 찾습니다. 2027년을 조사 대상으로 지정한 예시입니다. 실제 회계연도와 최종예산은 추가 확인이 필요합니다.

```sh
python3 outbound.py public check --agency 원주시 --year 2027 --project "로비도서관 조성" --keyword 전산장비 --minutes "https://clik.nanet.go.kr/minutes/viewer.do?collection=minutes&DOCID=CLIKR1797528256359885" --html review.html
```

보고서의 미확인 자료 아래 검색 링크를 열면 기관명·연도·사업명으로 검색합니다. 클릭할 때 해당 단어가 Google로 전송됩니다. 공식 사업명이 다르면 원문을 확인한 뒤 사업명을 수정하세요. 본문에서 발언을 찾았더라도 사용자 지정 연도와 같은 사업인지는 사람이 확인합니다.

### 3. 계획과 금액 대조하기

아래는 이미 가지고 있는 자료로 재현하는 수동 검토 방법입니다. 회의록에서만 표현이 다르면 `--keyword`를 붙입니다. 검토할 때마다 해당 사업의 자료를 한 명령에 함께 넣으세요. 아래는 네 자료를 한꺼번에 연결하는 **가상 자료 실습**입니다.

```sh
python3 outbound.py public check --agency 해솔시 --project "민원 자동 분류 시스템" --year 2027 --as-of 2027-03-05 --minutes samples/public/minutes.md --plan samples/public/plan.md --budget samples/public/budget.md --budget-line "민원 자동 분류 시스템 150,000,000원" --g2b samples/public/records.json --html practice.html
```

- `--minutes`, `--plan`, `--budget`에는 HTTPS로 제공되는 go.kr 하위 도메인의 공식 원문 또는 로컬 TXT·MD·HTML·PDF 파일을 지정합니다. 파일은 각각 16MB까지입니다. 이동 주소는 최종 주소를 사용하세요. 로컬 자료에는 파일명만 표시합니다.
- PDF에는 로컬 `pdftotext`가 필요합니다. 스캔본은 OCR 후 TXT로, HWP·HWPX는 필요한 표와 기관명·회계연도·문서 제목이 보이도록 PDF나 TXT로 내보내세요.
- `--budget-line`은 **사람이 최종 의결본 여부와 사업 항목을 확인한 경우에만** 씁니다. 문서 첫 부분의 기관·연도와 원문에 있는 사업명 및 금액을 대조합니다. 표에 단위가 따로 있으면 앞 280자 이내의 명확한 단위 표시를 사용합니다. 여러 열이 섞이거나 단위를 읽지 못하면 원문을 확인하세요. 최종 의결 여부 자체를 기계가 보증하지 않습니다.
- 기존 사용 발언이 다른 지자체의 사례인지 먼저 확인합니다. 해당 기관의 같은 사업이 맞으면 `--existing-reviewed`를 추가합니다. 기존 사용 표현과 교체·증설 계획이 함께 있으면 추가 수요를 검토합니다. 새 입찰공고가 연결되면 최신 공고를 우선 검토합니다.

### 4. 나라장터 원장과 브리핑 연결하기

실시간 공공데이터포털 조회에는 각 서비스의 이용 승인을 받은 본인 키가 필요합니다. 키는 로컬 숨김 입력으로만 저장하세요. 아래 명령의 볼트 경로는 자신의 경로에 맞춥니다.

```sh
python3 outbound.py env set --key DATA_GO_KR_API_KEY
python3 outbound.py g2b --keywords "전산장비,장비 교체" --tender-type thng --stages order_plan,prespec,bid_notice --vault ~/Documents/Hermes-GTM
```

기존 `public check` 명령에 `--vault ~/Documents/Hermes-GTM`을 추가하면 같은 볼트의 나라장터 감시 원장을 읽습니다. `--g2b`로 별도 JSON을 지정하면 그 파일을 먼저 씁니다. 이전 버전의 원장에 마감이나 번호가 없으면 감시를 다시 실행하세요.

- 기관명과 사업명은 유니코드·띄어쓰기를 정리해 일치하는 항목만 연결합니다. 연도는 명시된 연도, 사업명 속 연도, 게시일과 예정일이 같은 해인 경우의 추정 순으로 봅니다. 추정한 연도는 회계연도와 다를 수 있습니다. 기관 별칭이나 분할 발주는 직접 대조하세요.
- [발주계획](https://www.data.go.kr/data/15129462/openapi.do), [사전규격](https://www.data.go.kr/data/15129437/openapi.do), [입찰공고](https://www.data.go.kr/data/15129394/openapi.do)를 구분합니다. 마감 당일, 시각 오류, 정정·취소는 원문 확인이 필요합니다. 조회된 범위 밖의 변경은 반영되지 않습니다. 공고 조건이 없으면 첨부파일에서 면허·실적·지역 조건을 확인하세요.
- 키 없이도 `samples/public/records.json` 형식의 JSON을 직접 연결할 수 있습니다. 조회 결과 중 신규·변경분만 담긴 파일은 전체 이력이 아닙니다. Public Data Lens는 데이터셋을 찾을 때 쓰며 공고 근거로 쓰지 않습니다.
- 볼트의 `Market Intelligence/Procurement/Public`에 기관·사업·연도별 노트를 만듭니다. 재실행하면 동일 노트가 갱신됩니다. 별도 메모는 다른 노트에 두세요. 브리핑은 저장된 최근 5개 검토 기록을 보여 줍니다. 자료를 자동 재조회하지 않습니다.

```sh
python3 outbound.py briefing --vault ~/Documents/Hermes-GTM
```

자동화에서 `--json`을 붙이면 구조화된 출력을 받습니다. 종료 코드 1은 검색 후보 전부가 대조에 실패했거나 지정한 원문을 열지 못한 경우입니다. 2는 인자·파일·서비스 오류입니다. 자료를 생략했거나 문서 내용이 일치하지 않으면 해당 항목은 미확인으로 남습니다.
