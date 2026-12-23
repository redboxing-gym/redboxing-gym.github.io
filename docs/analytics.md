# 레드복싱 GA4 운영 및 이벤트 명세

분석 대상은 공개 웹사이트이며 상담 클릭은 상담 시도다. 통화 연결, 채팅 전송, 체험 신청, 결제 여부는 알 수 없다. 지점 간 성과는 같은 기간·채널·위치와 세션 수를 기준으로 비교한다. [UTM 운영표](analytics-utm.md)와 [병합용 JSON](gtm-redboxing.json)을 함께 사용한다.

## 게시 전 관리자 작업

1. 웹 컨테이너 GTM-K9GNFZK6의 현재 작업공간을 내보내 백업한다. 저장만 된 기존 ‘GA4 - 기본 태그’가 있는 작업공간을 확인한다. 별도 작업공간이면 미게시 변경도 함께 검토한다.
2. 관리 → 컨테이너 가져오기 → JSON 선택 → 대상 작업공간 → **병합 → 충돌 시 이름 변경**을 선택한다. 덮어쓰기를 피하고 상세 변경 미리보기에서 삭제 0, GA4 이벤트 태그 1, 맞춤 이벤트 트리거 1, 데이터 영역 변수 17개와 내장 Event를 확인한다. 재가져오기 시 RB 이름 충돌은 중복 발화 위험이 있으므로 취소하고 기존 항목과 비교한다. 파일의 숫자 ID는 로컬 참조용이다. 실제 계정 ID를 추정하지 않았다. [Google 병합 절차](https://support.google.com/tagmanager/answer/6106997)
3. 가져온 이벤트 태그의 측정 ID G-TTYZSXEX6V, 이벤트 이름 {{Event}}, 이벤트 설정 14행, 허용 목록 정규식, 이벤트당 1회, 전자상거래 꺼짐을 확인한다. 기본 태그를 추가하지 않는다. 기존 Initialization - All Pages 태그의 사용자 제공 데이터는 계속 끈다.
4. **기존 Google 태그의 구성 매개변수에 page_location = {{RB - rb_location}}, page_referrer = {{RB - rb_referrer}}를 연결한다.** 공유 이벤트 설정에서 page_category = {{RB - rb_category}}를 지정해 기본 page_view에 분류를 싣는다. page_view는 기본 태그에서 한 번만 전송한다. [구성 필드](https://developers.google.com/analytics/devguides/collection/ga4/reference/config)를 참고한다. 이 설정 없이 게시하면 자동 수집에서 원본 쿼리가 전송될 수 있다. 미리보기에서 첫 페이지뷰부터 확인한다.
5. GA4 관리 → 데이터 스트림 → 웹 → 향상된 측정에서 **외부 클릭**을 끈다. tel 및 오픈채팅 주소가 link_url로 넘어갈 수 있다. 문서 전체 스크롤, 사이트 검색, 파일 다운로드, 양식 상호작용, 동영상 참여, 브라우저 기록 기반 페이지 변경도 이 사이트에서는 끈다. 기본 페이지 로드와 자동 user_engagement는 유지한다. GTM의 다른 전체 클릭·링크 클릭 태그, 사용자 제공 데이터, 광고 개인 최적화, Google 신호 데이터도 점검한다. [향상된 측정 항목](https://support.google.com/analytics/answer/9216061)
6. 같은 웹 스트림의 데이터 수정에서 이메일 삭제와 쿼리 키 삭제를 켠다. email, phone, tel, name, token, code, uid, user_id, address, message 등을 등록한다. 허용한 UTM은 삭제 대상에서 뺀다. [데이터 수정](https://support.google.com/analytics/answer/13544947)은 보조 수단이다. 태그가 URL을 다시 읽거나 민감한 값이 보이면 게시를 보류한다.
7. 공개 전 운영 주체가 적용 지역, 분석 목적·항목, 쿠키·보유기간, Google 제공·국외 처리, 거부·철회 및 문의 방법을 검토하고 개인정보 처리방침에 반영한다. 동의가 필요한 경우 CMP와 Consent Initialization에서 analytics_storage 및 광고 관련 동의의 초기 거부와 선택 후 업데이트를 구성하고 기본·이벤트 태그 모두 동의 전 차단되는지 확인한다. 동의 모드만으로 무전송을 가정하지 않는다. 이 변경은 배너나 동의 저장을 구현하지 않는다. GTM 로더 자체는 페이지 로드 시 Google에 요청한다. 이 요청도 사전 차단해야 하는 운영 환경에서는 사이트 병합 전 별도 동의 연동이 필요하다.

## 측정 계약

모든 행동 이벤트에 branch, page_type, page_path를 넣는다. branch는 목적 지점이 우선이고 그 외에는 현재 지점 또는 common이다. page_type은 landing, branch, article, category, article_list다. page_path는 빌드된 공개 경로다. 글에서는 article_slug, article_category, article_title(공식 원고 제목 앞 100자)을 추가한다. 카테고리 목록에는 article_category를 넣는다. 기본 페이지뷰용 page_category와 클릭의 article_category는 의미가 다를 수 있다.

모든 클릭에는 사전 지정한 button_text, button_location, destination_type을 넣는다. 위치는 header, hero, body, price, directions, footer, floating, home_articles, pagination, article_cta, article_sidebar, related_articles다. 내부 링크만 destination_path를 넣고 공개 경로와 지정 섹션 해시만 허용한다. GTM 버전 1 변수의 이전 값을 지우기 위해 해당하지 않는 선택 키는 JS undefined로 덮는다. GA4에 문자열 undefined, null 또는 이전 값이 보이면 게시하지 않는다.

|이벤트|발생 조건과 destination_type|추가 정보|
|---|---|---|
|contact_click|data-contact 속성으로 지정한 체험 문의(trial), 지금 문의하기(now), 글 상단 지점 문의(branch) → contact|일반 문의 영역 진입|
|phone_click|지점 전화 링크 → phone|플로팅 포함|
|kakao_click|지점 오픈채팅 → kakao|플로팅 포함|
|article_cta_click|글 하단·사이드 상담 → phone 또는 kakao|전화·카카오톡만 1회. 같은 영역의 SNS·지도·탐색 링크는 각각 고유 이벤트|
|map_click|네이버 지도·길찾기 → map|지도 장소 ID로 지점 판별|
|social_click|지점 인스타그램 → social|푸터 포함|
|branch_click|지점 상세 이동 → branch|글 상담 영역에서도 지점 이동으로 집계|
|article_click|카드·본문 글 이동 → article|출발지가 글이면 출발 글 유지, 그 외 선택 글의 제목·슬러그·분류|
|related_article_click|관련 글 패널의 개별 글 → article|출발 글과 목적 경로|
|category_click|목록 필터 또는 홈 수동 전환 → category|target_category, 전체는 all. 홈은 탭·화살표·키보드·스와이프로 변경 시만, 경로 없음|
|article_list_click|전체 목록·페이지 번호·이전·다음 → article_list|목록 탐색 깊이|
|section_click|이용안내(#price)·오시는 길(#contact)·프로그램·시설·가이드·FAQ 등 → section|관심 영역 파악|
|detail_click|프로그램·시설 모달 열기 클릭 → modal|detail_id는 beginner, diet, fitness, mitt, gymGallery, stressGallery, privateGallery, freetimeGallery|
|home_click|브랜드를 통한 메인 복귀 → home|글·지점에서 메인으로 이동하는 경로|
|rss_click|RSS 링크 → rss|구독 관심, 구독 완료 여부는 모름|
|article_scroll|본문 25·50·75·90%에 각각 1회|scroll_percent 숫자|
|article_read_complete|90% 도달 이력과 활성 시간 기준 모두 충족 시 1회|active_seconds 숫자|

지도는 플레이스 ID가 있어도 지도 버튼이다. 별도 플레이스·예약 링크가 없어 naver_click, booking_click을 제외했다. 메뉴 열기·닫기, 맨 위, 모달 닫기, 갤러리 사진 넘김, 외부 근거·이미지 링크는 전환·콘텐츠 선택에서 제외한다. 다른 출처의 지도·영상 iframe 내부 행동은 볼 수 없다. 자동 순환은 기록하지 않는다.

### 읽기 추정

article.article-body 시작부터 하단 CTA의 위 여백 전까지를 본문으로 사용한다. 화면 아래쪽에서 고정 문의 바가 가리는 부분을 제외한 지점의 진행률을 계산한다. 본문이 보이는 동안 이미 넘긴 구간도 순서대로 기록한다. 짧은 글은 첫 화면에서 일부 구간이 기록될 수 있다. 새 문서 로드마다 초기화한다.

공백과 CTA를 뺀 글자 수를 20으로 나눠 올림한 초와 15초 중 큰 값을 요구한다. 예를 들어 1,200자는 60초다. 이는 운영용 추정치로 실제 속도 검증값이 아니다. 본문과 화면이 겹치고 탭이 보이며 창이 포커스를 가진 시간만 더한다. 진입·스크롤·키·포인터·포커스 후 30초를 넘긴 정지 시간은 제외하고 1초 타이머의 한 번 누적은 최대 1.25초로 제한한다. 글자 수 외 본문 텍스트를 전송하지 않는다. 이미지 위주 글, 탭 복귀, 빠른 점프, 레이아웃 이동, 긴 정독은 과대·과소 추정될 수 있다. 링크 이동을 지연하지 않아 차단기·오프라인·빠른 이탈 시 누락될 수 있다.

## GA4 보고서

- 관리 → 맞춤 정의 → 이벤트 범위 측정기준으로 branch, page_type, button_location, destination_type, page_category, article_category, target_category를 등록한다. 상세 비교가 필요할 때만 button_text, detail_id를 추가한다. 경로·제목·유입 출처·세션·참여시간은 기본 차원을 사용한다. article_slug, article_title, page_path, destination_path는 고유값이 많아 기본 등록을 권하지 않는다. 추천 목적지는 다음 page_view 경로로 확인하거나 실제 클릭 경로가 필요할 때만 destination_path를 등록한다.
- scroll_percent는 네 구간별 이벤트 수를 보려면 이벤트 범위 측정기준으로 등록한다. 합계는 의미가 없다. 맞춤 측정항목은 active_seconds(초) 하나를 선택 등록해 완료 이벤트 수로 나눈다. 전체 참여시간은 GA4 기본 측정항목을 사용한다.
- 주요 이벤트 후보는 phone_click, kakao_click, article_cta_click이다. 상담 관심 세션은 세 이벤트 중 하나라도 발생한 세션의 합집합으로 센다. 반복 클릭을 줄이려면 세션당 1회 집계를 검토한다. contact_click·지도·읽기 완료는 보조 지표로 둔다. 채널별 분석은 destination_type으로 세 이벤트를 합쳐 비교한다.
- 페이지 및 화면에서 글 경로별 조회수와 평균 참여시간을 본다. 탐색에서 page_view와 개별 글 경로만 필터링하고 page_category로 묶으면 카테고리별 글 조회수다. 카테고리 목록 자체 조회는 목록 경로로 별도 확인한다. 깊이별 도달률은 같은 글·기간의 해당 구간 이벤트 수를 글 조회수로 나눈다.
- 방문 페이지가 아티클인 세션을 세그먼트로 만들어 세션 소스/매체, 방문 경로, 주요 이벤트가 있는 세션을 비교한다. 중간에 거친 글은 같은 세션의 글 page_view → 선택적 branch_click 및 지점 page_view → 문의 이벤트 순서를 경로·유입경로 탐색에서 확인한다. 역방향 탐색으로 다른 경로도 확인한다. 동일 세션 내 여러 글의 기여는 겹칠 수 있고 인과관계나 실제 매출을 뜻하지 않는다. 별도 식별자나 저장소를 만들지 않는다.

## 검증과 유지보수

1. PR 검토 산출물 dist를 로컬에서 서비스한다. 관리자 승인 후 분리된 테스트 스트림·작업공간을 우선 사용한다. 미리보기만으로도 운영 수신이 가능하므로 전송 대상을 먼저 확인한다.
2. Tag Assistant 미리보기에서 첫 초기화 태그 1회, 클릭당 RB 태그 1회, 변수 탭에서 지점·위치·출발 글·채널을 본다. 두 지점을 번갈아 클릭하고 스크롤 뒤 상담 이벤트에 scroll_percent가 남지 않는지 확인한다. 허용하지 않은 이벤트에는 RB 태그가 발화하면 안 된다.
3. 네트워크의 collect 요청에서 en, dl, dr, ep.*, epn.*와 POST 본문을 디코딩해 허용한 UTM만 남고 전화·이메일·채팅 주소·테스트 쿼리가 없는지 점검한다. 동의 거부·철회 상태도 반복한다. [DebugView](https://support.google.com/analytics/answer/7201382)에서 테스트 기기를 선택해 page_view, 구간, 문의 매개변수와 중복 여부를 확인한다. 디버그 모드를 상시 켜지 않는다.
4. GA4 실시간에서 최근 30분 이벤트와 페이지 제목, 소스, 주요 이벤트가 테스트 세션과 맞는지 본다. 실시간·DebugView에서 서버 수신이 확인되어야 검증 완료다. 미리보기에서 태그가 실행된 것만으로 수신을 단정하지 않는다.
5. 새 글은 빌드의 공개 목록에 자동 반영된다. 새 페이지 유형은 scripts/build.py의 install_analytics에 등록한다. templates/analytics-head.html과 analytics-body.html을 수정하면 index.html과 articles/*.html 5개의 동일 블록도 동기화한다. 본문·발행일·구조화 데이터는 유지한다. 문의 이동 링크에는 data-contact 허용값을 지정한다. 같은 해시라도 속성이 없거나 미등록 값이면 일반 섹션 이동으로 기록한다. 목적지 변경 시 js/analytics.js의 지점 매핑과 테스트를 함께 갱신한다. 이벤트 추가 시 정규식·변수·선택 키 초기화·매핑·문서를 함께 바꾸고 중복 수집을 다시 확인한다.
6. [게시 검증](publishing.md)과 [분석 테스트](analytics-validation.md)를 수행한다. dist, 관리자 설정, 러너는 커밋 대상에서 제외한다. 문제가 있으면 관리자가 GTM의 이전 버전 복원과 사이트 변경 되돌리기 PR을 검토한다.
