# 해외영업 조사

제품에 맞는 국가를 고르고 공식 명단에서 구매처나 협력사를 찾습니다. 역할과 마감일을 원문에서 확인하세요.

## 14개 조사 경로

### 전용 조사 경로 8개

| 채널 | 확인할 수 있는 것 |
|---|---|
| [EEN 기업 간 협력 요청](https://een.ec.europa.eu/partnering-opportunities) | 제조·공급 상대를 찾는 유럽 기업의 요구사항, 참가 가능 국가와 게시 기한 |
| [캐나다 주요 수입업체](https://ised-isde.canada.ca/site/canadian-importers-database/en) | 품목명 또는 HS 코드로 확인한 조회 연도의 주요 수입 법인 |
| [EU CORDIS 연구과제](https://cordis.europa.eu/) | 과제 주관사, 연구 목표, 일정 |
| [미국 EPA ECHO](https://echo.epa.gov/) | 활성 주요 수질오염 관련 허가시설과 업종 |
| [유럽 TED 조달](https://ted.europa.eu/) | 입찰과 사전 공고, 참가·입찰 기한, 공개된 계약 결과 |
| [Shopify 파트너 디렉터리](https://www.shopify.com/partners/directory) | 국가별로 쇼핑몰 구축·이전·연동을 하는 회사와 제공 서비스 |
| [영국 Ofwat 물산업 혁신기금](https://waterinnovation.challenges.org/winners/) | 공개된 수도·하수 실증 과제의 수행사와 기술 |
| 경쟁사·공급사 도입 사례 | 공개 사례에서 이름이 확인된 도입처와 유통·실증 참여사. 일부 사이트와 사례 형식을 지원합니다. |

### 공개 웹 보조 검색 6개

파트너 모집, 공개 채용, 공식몰 행사, 기술 도입·연동, 지역 서비스 업체, 전시회 참가사를 찾습니다. 네이버와 DuckDuckGo Lite에서 채널별 첫 두 시장을 조회하고 기업 원문을 대조합니다. 지원 지역은 미국·영국·캐나다·호주·뉴질랜드·아일랜드·싱가포르·인도·독일·프랑스·네덜란드·일본입니다. [Clay 공개 템플릿](https://www.clay.com/templates) · [Greenhouse 공개 채용](https://docs.greenhouse.io/job-board)

## 실제 사례

| 제품 | 확인한 사실과 다음 질문 |
|---|---|
| 미국 누수 탐사 장비 | Spring Hill 시의 음향 조사 용역 87,500달러를 확인했습니다. 현장 용역사에 장비 비교 실증을 맡을 팀을 물어볼 수 있습니다. [시 회의 자료 21쪽](https://www.springhilltn.org/AgendaCenter/ViewFile/Agenda/1975?html=true#page=21) · [McKim & Creed 서비스](https://www.mckimcreed.com/services/engineering-services/water-asset-management/) |
| 수도 시설 기술 제휴 | Goodyear 시 납품 사례에서 관로 수리사 Achen-Gardner와 판매사 CPM Pipelines의 역할을 확인했습니다. 최근 참가사 명단으로 동종 후보를 더 찾을 수 있습니다. [FIDO 도입 사례](https://fido.tech/case-studies/city-of-goodyear-leak-locate/) · [미국수도협회 전시회](https://ace.awwa.org/exhibitors-sponsors-resources/) · [PICA 행사 안내](https://picacorp.com/event/awwas-ace26-annual-conference-expo-june-21-24-2026-washington-dc/) |
| 영국·EU 공동 실증 | 수도사업자, 탐지 기술사, 통신망 제공자의 역할을 나눠 후속 실증 기회를 찾습니다. [Affinity Water](https://www.affinitywater.co.uk/corporate/news/affinity-water-partners-with-lightsonic-and-openreach-to-tackle-water-leaks-using-fibre-optic-sensing-technology) · [Openreach](https://www.openreach.com/news/pioneering-fibre-optic-leak-detection-system-saves-2-million-litres-of-water-a-day) · [UAP4W 과제](https://waterinnovation.challenges.org/winners/uap4w/) · [EU Loop Sense 과제](https://cordis.europa.eu/project/id/101310796) |
| 유럽 OEM·포장 용기 | 스웨덴의 초도 약 400개는 제조 협력 요청입니다. 체코의 5천·1만 5천·3만 개는 견적 구간입니다. 익명 공고는 EEN에서 참가 국가와 기한을 확인합니다. [스웨덴 제조 요청](https://een.ec.europa.eu/partnering-opportunities/swedish-sme-seeks-manufacturer-plastic-and-electronic-product-equine) · [덴마크 재활용 포장 요청](https://een.ec.europa.eu/partnering-opportunities/danish-company-seeks-ppwr-compliant-recyclable-packaging-solutions-food) · [체코 생분해 용기 요청](https://een.ec.europa.eu/partnering-opportunities/czech-family-owned-company-searching-producer-biopolymer-biodegradable-and) |
| 산업용 수처리·여과기 | 수입 법인과 시설 운영사 목록에서 제품 사용처를 찾고 회사별 유통·운영 범위를 확인합니다. [캐나다 HS 842121 수입업체](https://ised-isde.canada.ca/app/ixb/cid-bdic/productReport.html?hsCode=842121) · [EPA 시설 자료](https://echo.epa.gov/tools/data-downloads) |

조달 공고는 품목과 참가 자격을 확인하세요. 도입 사례, 연구 과제, 수입 통계는 협력사와 사용처를 찾는 자료입니다. 조회 실패와 검색 결과 0건을 구분하세요.

## 해외 조사 명령

```sh
python3 outbound.py overseas discover --product 'Shopify 반품·교환 자동화 앱' --brief
```

에이전트는 반환된 형식으로 `--strategy`를 작성하고 `--save`로 수집 결과를 저장합니다. `--review`와 `--keep`으로 번호를 선택하고 `--notes`로 추가 원문과 판단을 기록합니다. `--html`은 보고서를, `--vault`는 검토한 후보의 영업 노트를 저장합니다. `--country`는 조사 지역을, `--planner local`은 기존 Ollama 사용을 선택할 때 붙입니다.
