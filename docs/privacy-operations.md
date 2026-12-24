# 홈페이지 개인정보 보호 운영 점검

2026-12-24 시행. 이번 배포는 방문 분석 중지와 현재 접속 정보 안내에 한정한다. /privacy/는 현재 운영 안내이며 미완성 처리방침은 docs/privacy-future-draft.html에 분리했다. 사업자별 처리 근거·수령자·국가·보관기간의 미확정 사항은 아래와 같다. 특히 기존 호스팅과 외부 통신에 관한 법적 검토는 분석 차단과 별도로 계속해야 한다.

운영자가 Google Signals, 참여 모델링 및 비즈니스 통계 공유, GA4 기본 쿠키 재정의 비활성화와 Google 데이터 처리 약관 동의, GTM 기본·행동 태그의 analytics_storage 필수 설정을 확인했다. GTM은 미게시 상태다. 아래 활성화 절차는 향후 별도 검토용이다. 현재는 저장소에 선택을 기록하지 않고 상태와 닫기만 제공한다. 분석 재개 전 반드시 방침과 배너의 분석 중지 문구를 새 고지로 교체하고 동의 절차와 실제 전송을 검증한다.

## 법령과 서비스 정책

- [개인정보 보호법 현행 본문](https://www.law.go.kr/법령/개인정보보호법)의 제2조·15조·16조에 따라 식별 가능성과 다른 정보와의 결합 가능성, 목적별 처리 근거와 최소 항목을 검토한다. 개인정보 수집·이용을 동의에 근거할 때 목적·항목·보유 및 이용기간·거부권과 불이익을 사전에 알려야 한다. 선택사항 거부로 기본 서비스를 제한하지 않는다. 제22조와 제22조의2에 따른 구분 동의와 만 14세 미만 법정대리인 동의 필요성도 확인한다. 현재 UI는 별도 동의나 연령 확인을 대신하지 않는다.
- 개인정보처리자에 해당할 때 제30조·31조, [시행령](https://www.law.go.kr/법령/개인정보보호법시행령) 제31조의 공개 방식 등을 확인한다. [개인정보위 2026년 4월 개정 안내](https://pipc.go.kr/np/cop/bbs/selectBoardArticle.do?bbsId=BS074&nttId=12021)와 [현행 안내서 목록](https://pipc.go.kr/np/cop/bbs/selectBoardList.do?bbsId=BS217&etc1=현재+안내서&mCode=G010030020)의 처리방침 작성지침을 참고해 홈페이지 범위, 목적, 보관, 자동 수집과 권리 행사를 나누고 모든 푸터에 굵은 밑줄 링크를 둔다. 현재 안내는 noindex,follow와 자기 canonical을 사용하고 사이트맵에서 제외했다. 확정 시 색인 여부와 두 사이트맵 및 검증 목록을 함께 검토한다.
- 제17조·26조·28조의8에 따른 제3자 제공, 처리위탁, 국외 이전은 계약과 실제 역할별로 별도 판단한다. 위탁이면 계약·공개·감독을, 국외 이전이면 허용 근거와 고지·보호조치를 확인한다. 별도 동의가 필요하면 이전 항목·국가·시기·방법·수령자와 연락처·목적·기간·거부 방법 및 효과를 명시하고 별도 절차를 검증한다. 분석 허용과 이전 동의를 구분한다. 제21조·29조·35~38조에 따른 파기·안전조치와 권리 요청 절차도 운영에 반영한다.
- [Google Analytics 한국 이용약관](https://marketingplatform.google.com/about/analytics/terms/kr/)의 개인정보 보호 조항에 따라 식별 가능한 정보 전송을 금지하고 쿠키, Google 분석과 처리 방식을 공개한다. 이는 서비스 이용 조건이다. 법이 모든 통계 쿠키에 같은 방식의 동의를 강제한다고 단정하지 않는다. 해외 이용자 관련 [Google EU 사용자 동의 정책](https://www.google.com/about/company/user-consent-policy/) 적용과 지역별 추가 요건은 전문가와 확인한다.

## 운영자 확인 사항과 확인 근거

2026-12-24 운영자 제공 정보 기준. 행신점(사업자 황창현)이 홈페이지의 운영·관리 및 방문 분석을 책임진다. 개인정보 보호책임자는 황석근, 연락처는 loveyou4781@gmail.com과 031-972-8899다. 별도 사업자인 을지로점은 소개 대상이며 상담·회원관리는 각 지점이 독립적으로 처리한다.

- 관리자 확인값은 이벤트 2개월, 사용자 14개월, 새 활동 시 사용자 식별자의 만료 시점 재설정 활성화다. 광고·리마케팅 미사용, 사용자 제공 데이터·외부 링크 자동 클릭·자동 스크롤 비활성화다. [GA4 보관 정책](https://support.google.com/analytics/answer/7667196)에 따라 탐색 등 개별 데이터의 기간과 표준 집계 보고서를 구분한다. 이전 이벤트가 매번 14개월 연장되는 것이 아니다. 만료된 개별 데이터는 월 단위 삭제 대상이다. 내보내기가 있으면 별도 보관·삭제 정책을 정한다.
- 사이트의 선택 유효기간은 180일이다. [GA4 쿠키 기본값](https://support.google.com/analytics/answer/11397207?hl=en)은 _ga와 _ga_* 모두 2년이다. [cookie_update 기본값](https://developers.google.com/analytics/devguides/collection/ga4/reference/config#cookie_update)은 true이며 태그 실행 페이지 로드마다 만료를 갱신한다. 관리 → 데이터 스트림 → 웹 → Google 태그 설정 → 쿠키 설정 재정의와 GTM의 cookie_expires, cookie_update, cookie_domain, cookie_path를 대조한다. 태그 설정이 우선하며 브라우저의 실제 만료 시각도 확인한다. GA4 재정의는 꺼져 있으며 GTM 재정의 여부는 별도 검증한다.

## 국외 이전과 공개 결정

1. [GA 한국 표준 약관](https://marketingplatform.google.com/about/analytics/terms/kr/)의 계약 당사자는 Google LLC이며 법무팀 우편 주소는 방침에 실었다. [GTM 정책](https://marketingplatform.google.com/about/analytics/tag-manager/use-policy/)과 [Google 처리 서비스 목록](https://business.safety.google/adsservices/)에서 GA와 GTM은 [데이터 처리 약관](https://business.safety.google/adsprocessorterms/)의 적용 가능 대상이다. 실제 계정 계약·약관 수락, 데이터 공유 옵션, 재위탁자와 처리 지역을 확인해 국내법상 수탁·제공 관계를 결정한다. [GTM 보안 안내](https://support.google.com/tagmanager/answer/9323295?hl=en)의 수신 후 14일 이내 삭제는 표준 HTTP 요청 로그에 한한다. 집계 진단 정보와 GA4 보관기간에 적용하지 않는다.
2. [GitHub 약관](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)과 [일반 개인정보처리방침](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement)에 명시된 GitHub, Inc.의 공개 주소를 제공했다. 미국 외 처리 가능성도 있다. 보안용 방문 IP는 GitHub의 자체 처리 목적도 있어 단순 수탁으로 단정하지 않는다. Pages 방문 IP의 고정 삭제일, 실제 수령자와 국가 목록은 공개 자료만으로 확정되지 않는다. Google과 GitHub의 미국 우편 주소가 실제 이전 국가·수령자 확정 근거는 아니다.
3. [개인정보 보호법 제28조의8](https://www.law.go.kr/LSW/lsLinkCommonInfo.do?lsJoLnkSeq=1033215841)상 이전 해당 여부와 근거를 서비스별로 문서화한다. 동의 근거이면 제2항의 항목, 국가·시기·방법, 수령자 명칭·연락처, 목적·보유기간, 거부 방법과 효과를 먼저 모두 고지한다. 계약 체결·이행에 필요한 위탁·보관 근거는 필요성과 법정 공개 또는 통지 요건을 충족할 때만 검토한다. 선택적인 통계에 자동 적용하지 않는다. GitHub 최초 요청은 배너보다 앞선다. 호스팅에 사전 동의가 필요하다면 이 배너로 해결할 수 없으므로 호스팅 구조부터 재검토한다. CDN·지도·영상도 별도로 판단한다.
4. js/consent.js의 transfer 기본값 pending에서는 분석 허용 버튼과 로더가 잠긴다. 안내 배너는 자동 표시하지 않고 쿠키 설정에서 상태를 보여 준다. 관리자 초안 4항의 검토 문단을 실제 고지로 교체한 뒤, 별도 동의 근거이면 separate로 변경한다. 체크되지 않은 국외 이전 선택란과 방문 분석 허용이 모두 필요하다. 거부하면 두 선택을 함께 철회하며 동의하지 않아도 서비스를 이용할 수 있다. 별도 동의가 불필요한 근거를 문서화한 경우에만 documented를 사용한다. 선택 저장 버전에 이전 방식을 포함해 이전 허용값을 재사용하지 않는다. OPT_OUT은 documented에서만 검토 가능하다. 별도 수령자마다 선택 분리가 필요하면 이 단일 선택란으로 운영하지 않는다.
5. 실제 최초 공개일이 시행일이다. 배포 성공 시각을 한국 날짜로 환산해 고정 기록하고 이후 변경 때 최초 시행일을 보존한다. 빌드 날짜를 자동으로 매번 넣지 않는다. 미성년자 이용, 동의 증빙, 안전조치와 권리 요청 담당 절차도 법률 검토한다. 이 사이트는 서버에 개인별 동의 이력을 저장하지 않는다.

## 코드와 관리자 설정

[Basic Consent Mode](https://developers.google.com/tag-platform/security/concepts/consent-mode)와 [구현 가이드](https://developers.google.com/tag-platform/security/guides/consent)를 따른다. js/consent.js의 mode 기본값 OPT_IN을 권장한다. 초기에는 태그 자체를 요청하지 않는다. 허용 시 정제된 페이지 변수, 네 항목 denied 기본값, analytics_storage만 granted로 갱신하는 명령, gtm.js 이벤트를 순서대로 큐에 넣고 GTM-K9GNFZK6을 한 번 로드한다. 직접 gtag.js와 noscript iframe은 없다. 동의 전 클릭·체류시간을 버리고 중간 허용 시 이미 지난 스크롤 구간을 제외한다.

- OPT_OUT은 별도 근거·지역·약관 검토와 공개 문구 수정 후에만 mode를 OPT_OUT, optOutReviewed를 true로 함께 바꾼다. 신규 방문 시 분석이 먼저 시작되며 거부를 상시 제공한다. 승인 표시 누락·알 수 없는 설정·저장소 접근 불가 시 차단한다. 정책 변경 시 version을 올린다. localStorage rb-consent에는 버전, yes/no, 만료 시각만 저장한다. 180일 후 다음 검사 시 기존 선택을 expired로 대체하고 재선택받는다. 저장소를 지우면 새 방문으로 처리한다.
- 거부·철회 시 맞춤 이벤트 중지, [GA 비활성화 플래그](https://developers.google.com/tag-platform/security/guides/privacy), 동의 갱신, 현재 호스트 루트에서 접근 가능한 _ga 및 _ga_* 삭제, 실행 중이면 새로고침을 적용한다. 다른 탭은 storage 이벤트와 페이지 복귀 때 재검사한다. 이미 진행 중인 통신, 타 도메인·다른 경로·HttpOnly 쿠키, 과거 서버 자료는 완전 삭제할 수 없다. 브라우저가 저장을 막으면 선택 지속을 보장하지 못한다.
- [기존 관리자 설정](analytics.md)의 기본 태그와 이벤트 17종, 정제된 URL·참조 변수 연결을 유지한다. GTM 재가져오기 금지. 미리보기에서 기존 두 태그에 analytics_storage 추가 동의 확인을 적용하고 Initialization에서 실제 허용 상태가 확인되는지 점검한다. 중복 CMP·동의 초기화, 별도 HTML 태그, 광고·링커·동의 우회 태그는 제거한다. ad_storage, ad_user_data, ad_personalization은 항상 denied다. 외부 클릭·사용자 제공 데이터·Signals·광고 기능을 끄고 이메일·민감 쿼리 삭제와 최소 보관 설정을 확인한다.
- 독립 테스트 스트림에서 최초·거부·철회 후 네트워크와 쿠키, 동의 탭, DebugView를 확인한다. 실제 Google 태그의 철회 시 마지막 전송 여부와 보관 설정은 로컬 모의 테스트로 확인할 수 없다. 설정 검증 전 운영 전송 금지.

## 외부 통신 점검

HTML 130개 기준으로 자동 리소스를 분류했다. 외부 서버는 연결 시 IP·브라우저 헤더·요청 경로·참조 출처를 받을 수 있다. 브라우저 정책·캐시·지연 로딩에 따라 요청 수가 다르다.

|구분|용도·범위|최소화 방안|
|---|---|---|
|[GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)|모든 문서·정적 파일, 보안용 IP 기록|민감한 주소 금지, 로그·계약 점검|
|jsDelivr, cdnjs, use.fontawesome.com, code.jquery.com|Bootstrap, 아이콘, 메인 스크립트|라이선스 확인 후 자체 호스팅, 사용하지 않는 의존성 정리|
|fonts.googleapis.com, fonts.gstatic.com|글꼴 CSS와 실제 글꼴|자체 제공 또는 시스템 글꼴 검토|
|OpenStreetMap 지도 2개, youtube-nocookie.com 영상 14개|iframe이 화면에 가까워지면 외부 통신과 하위 요청 가능. 쿠키 제한 도메인도 무통신은 아님|클릭 후 로드하는 대체 화면 검토|
|GTM·GA4|허용 후 태그, 쿠키 식별자와 행동 통계|동의 전 요청 차단, 광고 기능 금지, 게시 버전별 네트워크 재검사|
|전화·카카오톡·네이버 지도·인스타그램·외부 자료|링크 선택 시 이동. 별도 SNS 추적 SDK는 확인되지 않음|주소·전화 원문을 분석에 보내지 않고 외부 클릭 자동 측정 차단|

새 페이지는 scripts/build.py의 공개 경로에 등록하고 푸터와 공통 스크립트를 검증한다. 기존 메인·HTML 5개는 템플릿과 같은 블록을 유지한다. 새 Markdown은 자동 적용된다. 새 외부 리소스 도입 시 이 표와 방침을 다시 확인한다.

## 로컬 재현

기본 빌드 후 RUN_ANALYTICS_BROWSER=1 환경에서 python -m unittest discover -s tests -p test_consent.py -v 및 test_analytics.py를 각각 실행한다. Chromium에서 GTM을 로컬 응답으로 대체해 모의 쿠키와 수집 요청을 만들고 실제 전송은 차단한다. 별도 분석 회귀 검사는 GTM을 차단하고 17종의 계약과 링크 동작을 확인한다. 운영 Google 서버 수신이나 실제 계정 삭제를 검증하는 절차가 아니다.

현재 차단 상태와 별도 동의 방식은 test_consent.py에서 확인한다. 승인 이후 동작은 브라우저 테스트의 로컬 응답에서만 documented 또는 separate를 지정한다.
