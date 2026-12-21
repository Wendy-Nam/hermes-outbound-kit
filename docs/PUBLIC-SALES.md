# 공공사업 조사

공공기관에 장비를 팔려면 같은 사업의 계획, 예산, 입찰 공고를 함께 보세요. 시설 건립비와 장비 구입비는 따로 확인합니다.

## 원문 주소 없이 시작하기

AI 앱에서 키트 폴더를 열고 제품과 찾고 싶은 기관을 알려 주세요.

> 공공 체육센터에 출입 관리용 키오스크를 팔아. 개관을 앞둔 곳을 찾아서 올해 예산에 키오스크 구입비가 있는지 봐 줘. 발주가 나왔으면 품목과 마감일도 원문 링크로 보여 줘.

보고서의 원문 링크를 열어 각 문서의 기관, 사업명, 연도가 같은지 확인하세요.

| 어디서 볼까요? | 무엇을 볼까요? |
|---|---|
| 지방의회 회의록 | 어떤 문제가 나왔고 어느 부서가 맡았는지 |
| 업무계획서 | 기관이 하려는 일과 일정 |
| 확정예산서 | 올해 얼마를 편성했고 추경(추가경정예산)에서 얼마나 바뀌었는지 |
| 나라장터 | 실제로 살 품목, 입찰 마감일과 참여 조건 |

## 예산서에 나온 금액 읽기

**춘천 신북 반다비 체육센터**의 업무계획 21쪽의 132억 원은 2023~2027년 총사업비입니다. 2026년 예산은 본예산 28억 원, 1차 추경 38억 원, 2차 추경 51억 원이었습니다. 회의록의 13억 원은 2차 추경에서 늘어난 금액입니다. 보일러 구매·설치 공고는 2026년 7월 15일 마감됐습니다. 이 자료에서 키오스크 구입비와 발주는 확인하지 못했습니다. [업무계획](https://www.chuncheon.go.kr/cityhall/administrative-info/municipal-info/chuncheon-major-administration/major-plan/) · [확정예산서](https://www.chuncheon.go.kr/cityhall/administrative-info/housekeeping/budget-statement/2026/) · [회의록](https://clik.nanet.go.kr/minutes/viewer.do?collection=minutes&DOCID=CLIKR1793261055063733) · [보일러 공고](https://www.g2b.go.kr/pn/pnp/pnpe/UntyAtchFile/downloadFile.do?bidPbancNo=R26BK01625195&bidPbancOrd=000&fileSeq=2&fileType=&prcmBsneSeCd=01)

서울시 **아이 키우기 좋은 기업 지원** 사업의 세출예산서에 적힌 928,105천 원을 백만 원 단위로 반올림하면 업무계획의 928백만 원과 같습니다. 문서마다 금액 단위가 다를 때는 같은 단위로 바꿔 비교하세요. [업무계획](https://news.seoul.go.kr/welfare/archives/577554) · [세출예산서](https://news.seoul.go.kr/gov/archives/574426)

[가상 사업 보고서 미리 보기](../samples/public/demo.html)

## 직접 조사하기

사업명을 모르면 키트 폴더의 터미널에서 `python3 outbound.py public search 전산장비 --limit 5`로 회의록을 찾아보세요. [지방의정포털](https://clik.nanet.go.kr/)

기관과 사업명을 찾으면 아래 명령을 실행하고 `review.html`을 브라우저에서 여세요.

```sh
python3 outbound.py public auto --agency 춘천시 --year 2026 --project "신북 반다비 체육센터 건립" --html review.html
```

| 이럴 때 | 이렇게 하세요 |
|---|---|
| 회의록에서 사업을 다른 이름으로 부를 때 | `--keyword`에 그 표현을 넣으세요. |
| 이미 원문을 찾았을 때 | `--minutes`, `--plan`, `--budget`에 주소나 파일을 넣으세요. 이 자료만 보려면 `public check`를 쓰세요. |
| 나라장터에서 공고 PDF를 찾았을 때 | `public auto --notice`에 주소를 넣으세요. 원문에서 정정·취소 여부와 참가 조건을 다시 보세요. 표를 읽지 못하면 납품일과 입찰 마감일을 구분해 직접 확인하세요. |
| 최종 의결된 예산서에서 사업을 찾았을 때 | 표의 열과 단위를 확인한 뒤 `--budget-line`에 사업명과 금액이 있는 한 줄을 넣으세요. |
| 같은 기관과 사업에서 이미 쓰는 장비임을 확인했을 때 | `--existing-reviewed`를 넣고 교체하거나 늘릴 계획이 있는지 살펴보세요. |
| 조사한 근거로 메일 초안을 만들 때 | `--json`으로 결과를 저장하세요. `draft generate`에서 확인한 자료를 `--public-source plan`, `--public-source minutes`, `--public-source budget` 중 하나로 지정하세요. |
| 영업 폴더에 저장하거나 나라장터 감시 기록을 함께 볼 때 | `--vault`에 폴더를 지정하세요. 다른 감시 기록을 먼저 읽으려면 `--g2b`에 JSON 파일을 넣으세요. |

### 어디까지 찾나요?

- 서울·춘천·군산은 연도별 공식 문서 목록부터 봅니다. 다른 기관이거나 목록에 자료가 없으면 공개 검색으로 공식 문서를 찾습니다.
- 회의록은 최대 세 차례 검색해 첫 페이지를 봅니다. 계획 PDF는 6개, 본예산 PDF는 9개, 추경은 최대 5회차의 회차별 PDF 12개까지 확인합니다.
- 공식 `go.kr` HTTPS 주소나 내 컴퓨터의 TXT·MD·HTML·PDF를 읽습니다. 파일 하나는 16MB까지입니다. PDF를 읽으려면 Poppler의 `pdftotext`가 필요합니다. 스캔본, HWP, HWPX는 기관과 연도, 표의 값이 보이도록 텍스트나 검색 가능한 PDF로 바꿔 주세요.
- 검색이 실패했거나 여러 부서에 같은 사업명이 나오면 원문을 더 찾아보세요.

### 나라장터 공고를 실시간으로 확인하려면

승인받은 `DATA_GO_KR_API_KEY`가 필요합니다. 이미 찾은 공개 공고 PDF는 감시 기록 없이도 확인할 수 있습니다. [발주계획](https://www.data.go.kr/data/15129462/openapi.do) · [사전규격](https://www.data.go.kr/data/15129437/openapi.do) · [입찰공고](https://www.data.go.kr/data/15129394/openapi.do)
