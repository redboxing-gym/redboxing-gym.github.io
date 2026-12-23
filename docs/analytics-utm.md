# 외부 유입과 캠페인 운영

외부 홍보 링크에만 UTM을 붙인다. 배포 전에 실제 지점·홍보 내용·랜딩 경로를 확인한다. 아래 예시는 강좌나 혜택의 운영을 보장하지 않는다.

- utm_source는 발행 채널, utm_medium은 전달 방식, utm_campaign은 지점_목적_기간, utm_content는 소재·위치다. 예시의 202701은 2027년 1월을 뜻한다. 지점은 hangsin, euljiro, 공통은 common으로 고정한다. 경로와 캠페인의 지점을 함께 바꾼다.
- 소문자 영문으로 시작하고 영문·숫자·밑줄로 64자 이내로 쓴다. 대소문자·철자를 섞지 않는다. utm_id는 필요한 경우 영문으로 시작하는 내부 기획 코드로, utm_term은 사전에 정의한 광고 분류로만 사용한다. 이름, 계정, 채팅방 이름, 전화, 이메일, 실제 검색어, 개인 식별 코드는 금지한다.
- 브라우저 주소를 다시 쓰지 않는다. 분석용 URL은 위 6개 키에서 영문 시작, 영숫자·하이픈·밑줄 64자 이내만 허용한다. 구분자 포함 연속 숫자 7자리 이상은 제외한다. 같은 키는 마지막 유효값을 쓴다. 형식 검사로 개인 이름을 판별할 수 없으므로 발행자가 소재를 검수한다. 원본 링크의 다른 쿼리, 해시, 자동 광고 클릭 ID는 분석용 URL에서 제외한다.
- 디렉터리는 끝에 /를 넣고 HTTPS 최종 주소를 직접 사용한다. QR·단축 주소·앱 중계는 실제 기기에서 열어 최종 주소와 첫 page_view의 캠페인을 대조한다. 외부 서비스가 지운 값은 복원할 수 없다. 내부 링크로 복제하거나 주소에 덧붙이지 않고 GA4 세션 유입으로 후속 행동을 분석한다.

|매체·목적|배포용 예시|
|---|---|
|네이버 블로그|https://redboxing-gym.github.io/branches/hangsin/?utm_source=naver_blog&utm_medium=referral&utm_campaign=hangsin_guide_202701&utm_content=post_bottom|
|네이버 플레이스|https://redboxing-gym.github.io/branches/euljiro/?utm_source=naver_place&utm_medium=referral&utm_campaign=euljiro_visit_202701&utm_content=profile|
|인스타그램|https://redboxing-gym.github.io/branches/hangsin/?utm_source=instagram&utm_medium=social&utm_campaign=hangsin_visit_202701&utm_content=bio|
|카카오톡 단체방|https://redboxing-gym.github.io/branches/euljiro/?utm_source=kakao&utm_medium=messenger&utm_campaign=euljiro_guide_202701&utm_content=group|
|카카오톡 개인 공유|https://redboxing-gym.github.io/branches/hangsin/?utm_source=kakao&utm_medium=messenger&utm_campaign=hangsin_guide_202701&utm_content=personal|
|당근|https://redboxing-gym.github.io/branches/euljiro/?utm_source=daangn&utm_medium=referral&utm_campaign=euljiro_visit_202701&utm_content=local_post|
|오프라인 전단지 QR|https://redboxing-gym.github.io/branches/hangsin/?utm_source=flyer&utm_medium=qr&utm_campaign=hangsin_visit_202701&utm_content=front|
|주말 특별반 홍보|https://redboxing-gym.github.io/branches/euljiro/?utm_source=instagram&utm_medium=social&utm_campaign=euljiro_weekend_202701&utm_content=story|
|신규회원 등록 이벤트|https://redboxing-gym.github.io/branches/hangsin/?utm_source=naver_blog&utm_medium=referral&utm_campaign=hangsin_new_member_202701&utm_content=banner|

## 유입 확인

GA4 트래픽 획득에서 세션 소스/매체·캠페인·수동 광고 콘텐츠·방문 페이지를 본다. 처음 방문한 사용자의 최초 소스와 현재 세션 소스는 구분한다. messenger와 qr은 기본 채널 그룹에서 미분류될 수 있어 소스/매체 기준으로 비교한다.

- 네이버·구글·다음 자연검색은 GA4의 실제 소스와 자연 검색 분류를 우선한다. 검색 도메인이 추천으로 잡히면 보고서에 표시된 분류를 함께 기록한다. 검색엔진 전체 트래픽을 일괄 자연검색으로 바꾸지 않는다.
- 블로그·플레이스·인스타그램·카카오톡은 직접 게시한 링크의 UTM을 먼저 보고, 미태깅 유입은 전달된 참조 도메인만 사용한다. 외부 추천도 도메인 수준으로 비교한다. 앱 내 브라우저와 공유·중계 과정에서 참조 정보가 없으면 직접 유입 등으로 표시될 수 있다. 직접 입력과 유실을 구별할 수 없다.
- [Google Search Console 실적](https://support.google.com/webmasters/answer/7576553)에서 검색어·방문 페이지별 노출과 클릭을 확인한다. 익명 처리·집계 제한으로 모든 검색어를 알 수 없다. [네이버 서치어드바이저 콘텐츠 노출 및 클릭](https://searchadvisor.naver.com/guide/report-expose-ctr)에서는 등록 사이트의 검색 노출·클릭과 제공되는 검색어·콘텐츠 지표만 본다. 블로그·플레이스 전체 실적을 대신하지 않는다. 날짜·페이지별 집계 추세를 대조하고 특정 방문자의 검색어와 상담 클릭을 연결하지 않는다.

## 참조 URL을 어디까지 사용하는가

기본 태그의 page_referrer에는 rb_referrer를 연결한다. 예를 들어 검색 결과에서 들어올 때 https://search.naver.com/만 남긴다. 프로토콜·호스트·포트는 보존하고 경로, 검색어, 쿼리, 해시는 버린다. 참조 정보가 없으면 빈 값으로 둔다.

[Google의 유입 처리 기준](https://support.google.com/analytics/answer/11242841)에 따르면 자연검색 판별에는 참조 호스트와 검색 매개변수가 사용될 수 있다. 브라우저가 이미 출처만 제공하면 추가 손실은 없다. 전체 참조 주소가 있던 경우에는 검색 매개변수 제거로 일부 자연검색이 추천으로 잡힐 수 있다. 추천 사이트의 도메인은 구분해도 동일 호스트 내 게시물이나 경로별 서비스는 구분할 수 없다. [기본 채널 그룹](https://support.google.com/analytics/answer/9756891)과 세션 소스/매체를 함께 대조한다.

검색어 복구나 임의의 organic 지정은 하지 않는다. 운영자가 게시하는 홍보 링크는 위 표대로 네이버 블로그와 플레이스의 source를 분리하고, 같은 카카오톡 공유는 content의 group과 personal로 나눈다. 게시 후 첫 page_view에서 정제된 주소와 참조 출처를 확인하고 트래픽 획득에서 세션 캠페인별 문의 세션을 비교한다. 검색 유입 추세는 검색 도구의 방문 페이지별 클릭과 별도로 대조한다.
