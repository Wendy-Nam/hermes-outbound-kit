# 내 제품으로 해외 영업기회 찾기

키트 폴더를 Hermes·Claude Code·Codex에서 열고 `AGENT-QUICKSTART.md`를 읽도록 한 뒤 이렇게 요청하세요.

> 땅에 묻힌 수도관에서 물 새는 위치를 소리로 찾는 장비를 팔아. 제품에 맞는 국가에서 구매 공고와 현지 유통·실증 파트너를 찾아줘.

현재 연결된 에이전트가 제품의 쓰임과 구매 주체를 파악하고, 그들이 남기는 공개 문서를 기준으로 나라와 조사 채널을 고릅니다. 제품 설명이나 저장된 프로필로 시작할 수 있습니다. Python 3.11+와 인터넷 연결을 사용합니다. Clay, Apollo, LinkedIn, Apify 계정과 수집용 API 키는 필요 없습니다.

## 어떤 자료를 수집하나요?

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

필요하면 **파트너 모집, 공개 채용, 공식몰 행사, 기술 도입·연동, 지역 시공·서비스, 전시 참가** 페이지도 조회합니다. 네이버와 DuckDuckGo Lite에서 공개 페이지를 찾고 기업 원문을 열어 제품 관련 문구와 지역을 확인합니다. 보조 검색은 미국·영국·캐나다·호주·뉴질랜드·아일랜드·싱가포르·인도·독일·프랑스·네덜란드·일본의 지역 표기를 지원하며 한 채널당 처음 두 시장을 조회합니다. 채용은 공개 Greenhouse 공고를 확인합니다.

## 보고서에서 무엇을 보면 되나요?

1. **고른 국가와 자료**를 먼저 봅니다. 선정 이유는 제품을 어디에 팔 수 있을지 검증하는 가설입니다. 실제 원문에서 다른 시장의 후보를 찾으면 근거와 함께 추가할 수 있습니다.
2. **지금 대응할 요청**은 원래 공고의 제품 조건과 마감부터 확인합니다. 조달에서는 물품 납품과 현장 용역 범위, 참가 자격과 정정·취소 여부를 다시 확인합니다.
3. **유통·구축·실증 후보**는 업체의 역할, 기존 취급 제품, 서비스 지역과 협력 여지를 봅니다. 수입 기록이나 시설 등록은 시장을 조사하는 참고 자료로 남깁니다.
4. **조회 범위와 실패**를 봅니다. 원문에 접근하지 못한 경우와 관련 후보가 남지 않은 경우를 구분합니다. 검색 언어, 사이트의 공개 범위, 시점에 따라 결과가 달라집니다.

체코 EEN의 PHA 화장품 용기 제조 요청에서는 가정 퇴비화 인증, 유분 밀봉, 초도 소량 생산을 확인할 수 있습니다. 5천·1만 5천·3만 개는 견적 구간입니다. 발주량은 확인되지 않았습니다. [EEN 제조 요청 원문](https://een.ec.europa.eu/partnering-opportunities/czech-family-owned-company-searching-producer-biopolymer-biodegradable-and)

## 터미널과 에이전트 연동

```bash
python3 outbound.py overseas discover --product '쇼핑몰 주문과 ERP 재고를 동기화하는 앱' --brief
```

대화 에이전트는 위 결과의 JSON 형식에 맞춰 계획을 만들고 `--strategy - --json --save 원본.json`로 넘겨 수집합니다. 당일 수집한 자료에서 관련 후보 번호를 골라 `--review`와 `--keep`으로 확정하고, `--html`로 보고서를 저장합니다. `--notes`에 평가 JSON을 제공하면 후보별 근거와 판단을 함께 남길 수 있습니다. `--vault`는 검토를 마친 후보가 있을 때 Obsidian `Market Intelligence/Radar`에 기록합니다. [에이전트 스킬](../pack/skills/overseas-partner-research/SKILL.md)

이미 설치한 로컬 Ollama를 직접 쓰려면 `--planner local`을 명시합니다. 기본 조사 흐름에서는 현재 대화 에이전트가 계획과 근거 검토를 맡습니다.

```bash
python3 outbound.py overseas discover --product '쇼핑몰 주문과 ERP 재고를 동기화하는 앱' --planner local --html output/overseas.html
```

원하는 나라가 정해져 있으면 `--country`로 선택 범위를 좁힐 수 있습니다. 조사와 보고서에는 발송 과정이 포함되지 않습니다.
