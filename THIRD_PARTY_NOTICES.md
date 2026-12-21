# 제3자 출처와 라이선스

이 키트의 라이선스는 [LICENSE](LICENSE)에서 확인할 수 있습니다. 아래에는 함께 배포하는 코드와 문서의 원본 출처와 라이선스를 기록했습니다. 외부 서비스에서 가져온 공고·기사·데이터에는 해당 서비스와 원문의 이용 조건이 적용됩니다.

## 배포물에 포함된 코드와 문서

| 키트에 들어간 내용 | 원본과 라이선스 |
|---|---|
| 고객 정의, 후보 검수, 초안 검수 스킬 | [GTMOS](https://github.com/shyftai/GTMOS)의 문서 구조와 검수 기준을 바탕으로 작성했습니다. [참고한 버전의 라이선스](https://github.com/Wendy-Nam/GTMOS/blob/6eae4313aee169542bc7e8d2ed992a7214e92540/LICENSE) |
| 투자 기사 수집과 회사 발굴·채점·기록 | `Wendy-Nam/hermes-headhunt-kit`의 흐름을 영업에 맞게 바꿨습니다. MIT. 참고한 커밋은 `15c11f730fce70486dc66b249efa936436fd219b`입니다. |
| 채용 검색, 공개 ATS, 웹 문서 읽기 | [hermes-agent-kit](https://github.com/Wendy-Nam/hermes-agent-kit/tree/76e15170a2dc8b2bce270bd50e07287a14c3dd6b) 및 같은 버전의 [hermes-job-hunt-for-korean](https://github.com/Wendy-Nam/hermes-job-hunt-for-korean/tree/76e15170a2dc8b2bce270bd50e07287a14c3dd6b)의 스킬과 공개 응답 형식을 활용했습니다. [MIT 라이선스](https://github.com/Wendy-Nam/hermes-agent-kit/blob/76e15170a2dc8b2bce270bd50e07287a14c3dd6b/LICENSE) |
| 한국어 문장 다듬기, 네이버 뉴스 검색 | [NomaDamas/k-skill](https://github.com/NomaDamas/k-skill/tree/50d7bb30f9e2d6b8b09da1055d497fe616820e30)의 공개 스킬을 활용했습니다. [MIT 라이선스](https://github.com/NomaDamas/k-skill/blob/50d7bb30f9e2d6b8b09da1055d497fe616820e30/LICENSE) |
| 영문 문장 패턴 자료 | Siqi Chen의 [blader/humanizer 2.5.1](https://github.com/blader/humanizer)을 바탕으로 수정했습니다. [배포물에 포함된 MIT 라이선스](pack/skills/korean-humanizer/references/humanizer-LICENSE) |
| 녹음 파일 전사 | [Wendy-Nam/Plaud-Groq-transcribe](https://github.com/Wendy-Nam/Plaud-Groq-transcribe)를 바탕으로 미팅 정리를 연결했습니다. 원본 README에 MIT로 표기돼 있습니다. [라이선스 안내](https://github.com/Wendy-Nam/Plaud-Groq-transcribe#license) |

GTMOS 원본은 [Legal Disclaimer](https://github.com/Wendy-Nam/GTMOS/blob/6eae4313aee169542bc7e8d2ed992a7214e92540/LEGAL-DISCLAIMER.md)와 [Acceptable Use Policy](https://github.com/Wendy-Nam/GTMOS/blob/6eae4313aee169542bc7e8d2ed992a7214e92540/ACCEPTABLE-USE.md)를 함께 고지합니다.

## 참고한 프로젝트와 연결하는 서비스

- 설치·서버 구성은 `Wendy-Nam/hermes-kit`, `Wendy-Nam/hermes-vps-setup`, [Hermes Agent](https://github.com/NousResearch/hermes-agent/tree/v0.21.7), [oh-my-hermes](https://github.com/rlaope/oh-my-hermes/tree/v2.0.5)의 동작을 참고했습니다. 키트에서는 Hermes Agent 설치를 선택할 수 있습니다.
- [Public Data Lens](https://github.com/Wendy-Nam/public-data-lens)는 공공데이터 목록을 찾는 외부 서비스입니다. 키트에는 이 서비스에 접속하는 코드가 들어 있습니다. 조회하는 기관명이나 검색어는 서비스로 전달됩니다. 키트는 `X-Datanav-No-Log: 1`을 전송합니다. 검토한 공개 베타의 사용 한도는 IP당 초당 2회이며, 순간 최대 20회입니다. [서비스 이용 조건과 로그 안내](https://github.com/Wendy-Nam/public-data-lens/tree/8886dcd2b1c69e4a965b1fb331f9543ba18a2013)
- `web-reader`는 읽을 페이지 주소를 Jina Reader에 보냅니다. `naver-news-search`는 검색어를 k-skill이 운영하는 프록시로 보냅니다. 인증 정보가 들어간 URL과 고객 내부 정보는 입력하지 마세요.
- k-skill의 조달·공시 도구와 `job-posting-match`는 조사 범위를 검토할 때 참고했습니다. 해당 구직 스킬의 원본은 개인 구직 용도의 조회로 범위를 제한하며, 조직 단위 조회나 대량 수집에는 사용하지 않습니다.

## MIT License

저작권 고지는 위에서 소개한 GTMOS, Wendy Nam의 키트, k-skill, blader/humanizer, Public Data Lens, Hermes Agent 순으로 적었습니다. 공통 MIT 허가문은 아래와 같습니다.

```text
Copyright (c) 2026 Shyft.ai
Copyright (c) 2026 Wendy Nam (남서아)
Copyright (c) 2026
Copyright (c) 2025 Siqi Chen
Copyright (c) 2026 HIKE Lab (Public Data Lens — 공공데이터 렌즈)
Copyright (c) 2025 Nous Research

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
