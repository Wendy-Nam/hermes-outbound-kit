# 공공사업 조사

사업이 시작된 이유, 정해진 예산, 실제 발주 품목을 같은 기관·사업명으로 대조합니다.

| 자료 | 확인할 내용 |
|---|---|
| 지방의회 회의록 | 문제를 제기한 부서와 사업 추진 배경 |
| 업무계획서 | 사업 범위와 일정 |
| 확정예산서 | 해당 연도 편성액과 추경 증감 |
| 나라장터 | 발주 품목, 마감일과 참여 조건 |

## 원문 주소 없이 시작하기

사업명을 모르겠다면 에이전트에 기관을 찾아 달라고 하거나 `public search 전산장비 --limit 5`로 [지방의정포털](https://clik.nanet.go.kr/)을 검색하세요. 기관과 사업이 정해지면 해당 회계연도를 넣습니다.

```sh
python3 outbound.py public auto --agency 춘천시 --year 2026 --project "신북 반다비 체육센터 건립" --html review.html
```

- **춘천** 업무계획 21쪽의 132억 원은 2023~2027년 총사업비입니다. 2026년 예산은 본예산 28억 원, 1차 추경 38억 원, 2차 추경 51억 원입니다. 회의록의 13억 원은 2차 추경 증가분입니다. 관련 보일러 구매·설치 공고는 2026년 7월 15일 마감됐고, 키오스크 구매 예산과 발주는 확인되지 않았습니다. [업무계획](https://www.chuncheon.go.kr/cityhall/administrative-info/municipal-info/chuncheon-major-administration/major-plan/) · [확정예산서](https://www.chuncheon.go.kr/cityhall/administrative-info/housekeeping/budget-statement/2026/) · [회의록](https://clik.nanet.go.kr/minutes/viewer.do?collection=minutes&DOCID=CLIKR1793261055063733) · [보일러 공고](https://www.g2b.go.kr/pn/pnp/pnpe/UntyAtchFile/downloadFile.do?bidPbancNo=R26BK01625195&bidPbancOrd=000&fileSeq=2&fileType=&prcmBsneSeCd=01)
- **서울** 아이 키우기 좋은 기업 지원의 세출예산서 금액 928,105천 원을 백만 원 단위로 반올림하면 업무계획의 928백만 원과 일치합니다. [업무계획](https://news.seoul.go.kr/welfare/archives/577554) · [세출예산서](https://news.seoul.go.kr/gov/archives/574426)

## 직접 조사하기

| 필요한 작업 | 옵션 |
|---|---|
| 회의록에 다른 표현이 나올 때 | `--keyword`에 공개 검색어를 넣습니다. |
| 확인한 원문이 있을 때 | `--minutes`, `--plan`, `--budget`을 넣습니다. 지정한 자료만 대조하려면 `public check`를 사용합니다. |
| 별도로 찾은 공고가 있을 때 | `public auto --notice`로 나라장터 공고 PDF를 지정합니다. 정정·취소 여부와 자격은 최신 원문에서 확인하세요. |
| 최종 의결본의 예산 행을 직접 확인했을 때 | 단위와 열을 대조한 뒤 `--budget-line`에 사업명과 금액을 넣습니다. |
| 이미 사용한다는 발언을 확인했을 때 | 같은 기관과 사업인지 확인한 뒤 `--existing-reviewed`를 넣고 교체·증설 필요를 살핍니다. |
| 보고서를 초안에 활용할 때 | `--json`으로 저장한 뒤 `draft generate`에 `--public-source plan`, `minutes`, `budget` 중 확인한 근거를 지정합니다. |
| 나라장터 원장 연결과 기록 저장 | `--vault`로 같은 영업 폴더의 감시 기록을 읽고 노트를 저장합니다. `--g2b`로 별도 JSON을 우선 지정할 수 있습니다. |

**검색 범위** 서울·춘천·군산은 연도별 공식 목록을 먼저 확인합니다. 그 외 기관이나 목록에 자료가 없는 경우 공개 검색으로 공식 문서를 찾습니다. 회의록은 첫 페이지 기준 최대 세 차례, 계획 PDF는 6개, 본예산 PDF는 9개, 추경은 최대 5회차의 회차별 PDF 12개까지 대조합니다.

**문서 조건** 공식 `go.kr` HTTPS 원문 또는 로컬 TXT·MD·HTML·PDF를 문서당 16MB까지 읽습니다. PDF에는 Poppler의 `pdftotext`가 필요합니다. 스캔본과 HWP·HWPX는 필요한 표와 기관·연도가 보이도록 텍스트나 PDF로 변환하세요. 검색이 실패했거나 여러 부서에서 같은 사업명이 확인되면 원문을 추가로 대조하세요.

**나라장터 감시** 실시간 조회에는 승인받은 `DATA_GO_KR_API_KEY`가 필요합니다. 감시 원장 없이 공개 공고 PDF를 대조할 수 있습니다. [발주계획](https://www.data.go.kr/data/15129462/openapi.do) · [사전규격](https://www.data.go.kr/data/15129437/openapi.do) · [입찰공고](https://www.data.go.kr/data/15129394/openapi.do)

거래처나 금액을 가정한 연습 결과도 볼 수 있습니다. [가상 사업 보고서](../samples/public/demo.html)
