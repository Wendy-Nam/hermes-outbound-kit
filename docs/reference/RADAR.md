# 국내 조사 자료

제품과 맞는 자료에서 연락할 이유를 찾고, 실제 구매 여부는 후속 문서나 대화로 확인하세요.

| 고객 상황 | 볼 자료 | 확인할 항목 |
|---|---|---|
| 업무 확대·인력 충원 | 채용 공고와 투자 기사 | 담당 업무, 실제 사용 기술, 투자금 사용처 |
| 지역 문제·시설 개선 | 지방의회 회의록과 사업 공고 | 담당 부서, 사업화 여부와 최종 예산 |
| 공공기관 정보화·보안 | 공공SW 수요예보 | 발주 분기, 최신 사전규격과 입찰 조건 |
| 복지·체육시설 위탁 | 지방의정포털의 민간위탁 동의안 | 최신 운영사, 위탁 범위와 차기 공모 자격 |
| 생산설비 도입 | 한국거래소 공시의 자금 사용목적 | 정정 공시, 설치 계획과 집행 여부 |
| 공장·창고 이전 | 산업단지 입주수요조사 | 희망 면적, 업종과 실제 계약 여부 |
| 상담·마케팅 도구 연동 | 개인정보 처리방침 | 위탁업체와 변경 내역, 적용 범위 |

<a id="cases"></a>

## 실제 사례

| 자료 | 원문에서 찾은 내용 |
|---|---|
| 민간위탁 동의안 | 강남구 치매안심센터 동의안에는 직전 운영사, 2025~2027년 위탁기간, 지역·기관 요건이 나옵니다. 최신 선정 결과를 별도로 확인하세요. [의안 396번 심사보고서](https://www.gncouncil.go.kr/attach/council_text/321/321_10.pdf#page=3) · [본회의 결과](https://www.gncouncil.go.kr/viewer/minutes.do?uid=8181) |
| 공공SW 수요예보 | 공정위 2027년 자료에서 정보화전략계획 용역 8억 7,900만 원, 1분기 발주 예정으로 확인했습니다. 후속 시스템 구축은 별도 사업입니다. [공정위 해당 사업](https://data.kosw.or.kr/egovdata/cmm/main/demandForecastList.do?pageUnit=20&releaseId=1796604775656&sheetIndex=5&sheetName=SW%EA%B5%AC%EC%B6%95&searchKeyword=%EA%B3%B5%EC%A0%95%EC%9C%84+AI+%EC%A0%84%ED%99%98+%EB%B0%8F+%EC%82%AC%EA%B1%B4%C2%B7%ED%96%89%EC%A0%95+%ED%94%8C%EB%9E%AB%ED%8F%BC+%EA%B5%AC%EC%B6%95+BPR%2FISP) |
| 투자설명서 | 티엘비 베트남 제2공장 투자계획에서 홀가공과 동도금 설비 품목, 설치 일정을 찾았습니다. 최신 발주와 공급사 선정 여부를 확인하세요. [티엘비 투자설명서](https://kind.krx.co.kr/external/2026/07/02/000256/20260702000637/10601.htm#:~:text=PCB%20%EC%83%9D%EC%82%B0%EB%9D%BC%EC%9D%B8%20%EA%B5%AC%EC%B6%95%20%EA%B3%84%ED%9A%8D%20%EC%83%81%EC%84%B8) |
| 산업단지 공람 | 음성 중부특장차클러스터 계획서에서 입주 희망 업체 14개사와 희망 면적을 찾았습니다. 계약 체결 여부는 미확인입니다. [음성군 공고 붙임 4](https://eminwon.eumseong.go.kr/emwp/gov/mogaha/ntis/web/ofr/action/OfrAction.do?Key=B_Subject&context=NTIS&countYn=Y&homepage_pbs_yn=Y&initValue=Y&jndinm=OfrNotAncmtEJB&method=selectOfrNotAncmt&methodnm=selectOfrNotAncmtRegst&not_ancmt_mgt_no=53794&not_ancmt_se_code=01%2C02%2C03%2C04%2C05&ofr_pageSize=10&subCheck=Y&title=%EA%B3%A0%EC%8B%9C%EA%B3%B5%EA%B3%A0) |
| 개인정보 처리방침 | 카페24의 2025년 7월 개정 공지에서 채널코퍼레이션이 채팅 상담 수탁업체로 추가됐습니다. 현재 적용 서비스와 연동 여지를 확인하세요. [카페24 개정 공지](https://help.cafe24.com/notice/cafe24-notice/20250702_privacy_policy_update/) |

<a id="commands"></a>

## 터미널에서 쓰기

```sh
python3 outbound.py radar --product "공장 자동화 설비" --plan
```

`--plan`은 검색 전 자료 선택을 확인하는 옵션입니다. 실제 단독 조사에는 `--html`로 보고서 경로를 지정하세요. 에이전트가 조사할 때는 `--brief`의 형식에 맞춰 `--strategy`를 제출하고 `--review`, `--keep`으로 원문을 대조한 결과를 남깁니다.

설정은 `--config`, 현재 폴더의 `setup.json`, 설치 폴더의 `outbound-profile.json`에서 찾습니다. `--product`로 새 제품을 넣으면 기존 제품 설명을 가져오지 않으며 연락 금지 목록은 적용합니다. `--vault`는 검토 결과를 영업 폴더에 저장합니다. 로컬 모델은 `--planner local` 또는 `--planner auto`를 선택할 때 사용합니다.

## 조사 범위와 한계

- 회의록은 최근 2년, 공식 공고는 최근 100일, 위탁 의안은 최근 3년에서 일부 원문을 조회합니다. 수요예보는 공개된 올해·내년 목록을 봅니다.
- 공시는 최근 730일 중 최대 12개 원문을 확인합니다. 산업단지는 일부 공고의 첨부 PDF를 확인하며 Poppler의 `pdftotext`가 필요합니다. 처리방침은 일부 상담·마케팅 도구를 대상으로 합니다.
- 외부 검색에 쓰이는 제품과 검색어는 공개 가능한 표현을 사용하세요. 원문을 읽지 못한 경우 수요 여부를 미확인으로 남깁니다.
