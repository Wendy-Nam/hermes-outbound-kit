# 국내에서 영업할 곳 찾기

채용 공고에는 새 직원이 맡을 일이 나옵니다. 생산설비를 판다면 공시나 증설 계획도 보세요.

## 이렇게 물어보세요

> 공장에 PCB 홀가공 장비를 팔아. 최근 공장 증설을 발표한 회사를 찾아서 어떤 장비가 필요한지, 설치 일정은 언제인지 원문과 함께 보여 줘.

| 어떤 곳을 찾나요? | 어디서 볼까요? | 무엇을 확인하나요? |
|---|---|---|
| 팀을 늘리는 회사 | 채용 공고, 투자 기사 | 새로 뽑는 사람의 업무, 실제로 쓰는 기술, 투자금 사용처 |
| 지역 시설을 개선하려는 부서 | 지방의회 회의록, 사업 공고 | 담당 부서, 사업 추진 여부와 최종 예산 |
| 정보화·보안 사업을 준비하는 공공기관 | 공공SW 수요예보 | 발주 예정 분기, 최신 사전규격과 입찰 조건 |
| 복지·체육시설을 운영하는 기관 | 지방의정포털의 민간위탁 동의안 | 최근 운영사, 맡은 일, 다음 공모에 참여할 자격 |
| 생산설비를 늘리려는 회사 | 한국거래소 공시 | 자금 사용처, 설치 일정, 정정 공시와 집행 여부 |
| 공장·창고를 옮길 회사 | 산업단지 입주수요조사 | 업체의 업종, 희망 면적, 실제 계약 여부 |
| 상담·마케팅 도구를 쓰는 회사 | 개인정보 처리방침 | 업무를 맡긴 업체, 바뀐 내용, 적용 범위 |

<a id="cases"></a>

## 실제 사례

- **민간위탁 동의안.** 강남구 치매안심센터 동의안에서 직전 운영사, 2025~2027년 위탁기간, 지역·기관 요건을 볼 수 있습니다. 현재 운영사를 확인하려면 최신 선정 결과를 찾아보세요. [의안 396번 심사보고서](https://www.gncouncil.go.kr/attach/council_text/321/321_10.pdf#page=3) · [본회의 결과](https://www.gncouncil.go.kr/viewer/minutes.do?uid=8181)
- **공공SW 수요예보.** 공정위 2027년 자료에는 8억 7,900만 원 규모의 정보화전략계획 용역이 1분기 발주 예정으로 나옵니다. 후속 시스템 구축을 찾으려면 별도 사업의 공고를 확인하세요. [공정위 해당 사업](https://data.kosw.or.kr/egovdata/cmm/main/demandForecastList.do?pageUnit=20&releaseId=1796604775656&sheetIndex=5&sheetName=SW%EA%B5%AC%EC%B6%95&searchKeyword=%EA%B3%B5%EC%A0%95%EC%9C%84+AI+%EC%A0%84%ED%99%98+%EB%B0%8F+%EC%82%AC%EA%B1%B4%C2%B7%ED%96%89%EC%A0%95+%ED%94%8C%EB%9E%AB%ED%8F%BC+%EA%B5%AC%EC%B6%95+BPR%2FISP)
- **투자설명서.** 티엘비 베트남 제2공장 투자계획에는 홀가공과 동도금 설비, 설치 일정이 나옵니다. 발주가 났는지, 이미 공급사를 골랐는지 확인하세요. [티엘비 투자설명서](https://kind.krx.co.kr/external/2026/07/02/000256/20260702000637/10601.htm#:~:text=PCB%20%EC%83%9D%EC%82%B0%EB%9D%BC%EC%9D%B8%20%EA%B5%AC%EC%B6%95%20%EA%B3%84%ED%9A%8D%20%EC%83%81%EC%84%B8)
- **산업단지 공람.** 음성 중부특장차클러스터 계획서에는 입주를 희망한 업체 14곳과 각각의 희망 면적이 나옵니다. 계약 여부는 따로 확인하세요. [음성군 공고 붙임 4](https://eminwon.eumseong.go.kr/emwp/gov/mogaha/ntis/web/ofr/action/OfrAction.do?Key=B_Subject&context=NTIS&countYn=Y&homepage_pbs_yn=Y&initValue=Y&jndinm=OfrNotAncmtEJB&method=selectOfrNotAncmt&methodnm=selectOfrNotAncmtRegst&not_ancmt_mgt_no=53794&not_ancmt_se_code=01%2C02%2C03%2C04%2C05&ofr_pageSize=10&subCheck=Y&title=%EA%B3%A0%EC%8B%9C%EA%B3%B5%EA%B3%A0)
- **개인정보 처리방침.** 카페24의 2025년 7월 개정 공지에서 채널코퍼레이션에 채팅 상담을 맡긴다는 내용을 찾았습니다. 어느 서비스에서 쓰는지, 우리 도구를 연결할 수 있는지 보세요. [카페24 개정 공지](https://help.cafe24.com/notice/cafe24-notice/20250702_privacy_policy_update/)

<a id="commands"></a>

## 터미널에서 쓰기

키트 폴더에서 실행하면 공장 자동화 설비를 어디서 조사할지 보여 줍니다.

```sh
python3 outbound.py radar --product "공장 자동화 설비" --plan
```

- **바로 조사하기** `--plan`을 빼고 `--html` 뒤에 보고서 파일 경로를 넣으세요.
- **AI에 맡기기** AI가 `--brief`로 검색 계획의 형식을 받아 `--strategy`에 계획을 넣습니다. `--review`에 결과 파일을, `--keep`에 원문을 확인한 후보 번호를 넣습니다. `--vault`로 영업 폴더에 저장할 수 있습니다.
- **제품 설정 불러오기** `--config`에 설정을 직접 지정할 수 있습니다. 지정하지 않으면 키트 폴더의 `setup.json`, 설치 폴더의 `outbound-profile.json`을 찾습니다. `--product`로 새 제품을 넣으면 새 설명을 쓰고 연락 금지 목록은 그대로 적용합니다.
- **기존 로컬 모델 쓰기** 원할 때만 `--planner local` 또는 `--planner auto`를 선택하세요.

## 조사 범위와 한계

- 회의록은 최근 2년, 공식 공고는 최근 100일, 위탁 의안은 최근 3년의 일부 원문을 읽습니다. 공공SW 수요예보는 공개된 올해와 내년 목록을 봅니다.
- 공시는 최근 730일 중 최대 12개 원문을 읽습니다. 산업단지 공고는 일부 첨부 PDF를 보며 Poppler의 `pdftotext`가 필요합니다. 개인정보 처리방침은 일부 상담·마케팅 도구에 한해 살펴봅니다.
- 공개해도 되는 제품 설명과 검색어를 쓰세요. 원문을 못 읽었다면 수요는 ‘미확인’으로 남기세요.
