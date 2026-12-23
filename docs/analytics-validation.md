# 방문 분석 검증 기록

2026-12-23, Windows 임시 복제본(core.autocrlf=false), Python 3.14.6, Playwright Chromium 153. 실제 운영 전송 없이 빌드 결과를 검사했다. CI의 Python 3.12 결과는 PR의 content-check에서 확인한다.

## 재현

[기본 검사](publishing.md)에 더해 Playwright와 Chromium을 준비한 환경에서 실행한다. 분석 테스트는 방금 빌드한 dist를 사용하므로 먼저 빌드한다.

```powershell
python scripts/check_changes.py
python -m unittest discover -s tests -v
python scripts/build.py
python scripts/validate.py
$env:RUN_ANALYTICS_BROWSER = '1'
python -m unittest discover -s tests -p test_analytics.py -v
$env:RUN_BROWSER_TESTS = '1'
python -m unittest discover -s tests -p '*browser.py' -v
```

## 확인 범위

- 131개 HTML에서 Google·Naver 소유권 확인 파일 2개를 제외한 129개에 GTM 로더와 noscript 각각 1개를 확인했다. 메인 1개, 지점 2개, 글 102개(기존 HTML 5개와 공개 Markdown 97개), 목록·카테고리·페이지네이션 24개다. 초안 1개와 관리 문서는 배포물에서 제외했다.
- 분석 브라우저 테스트는 가상 호스트 local.test의 dist 파일만 제공하고 외부 요청을 차단한다. 전체 공개 페이지 링크를 합성 클릭해 중복과 미분류 내부·연락 링크를 검사했다. 1440px과 390px 대표 화면에서 지점별 목적지, 아이콘, 동적 요소, 카테고리 전환, CTA, 관련 글을 확인했다. 모바일 터치로 을지로 전화 이벤트를 확인했다. 실제 전화 연결과 외부 채팅은 실행하지 않았다.
- 테스트 쿼리에서 UTM 유지, 이메일·전화 형태·해시·참조 경로 제외, 이전 글 필드 초기화, GTM 차단 중 메뉴 동작, 숨김 상태와 가상 시계, 본문 네 구간·완료 1회 조건을 검사했다. 가상 숨김은 document.hidden을 테스트에서 바꾼 것이다. 실제 모바일 OS의 백그라운드 정지, GitHub Pages 리다이렉트, 앱별 참조 전달은 검증하지 않았다.
- JSON은 [컨테이너 버전 리소스](https://developers.google.com/tag-platform/tag-manager/api/reference/rest/v2/accounts.containers.versions)와 대조해 가져오기 형식 v2로 작성했다. 테스트는 태그 유형·측정 ID·허용 목록·트리거 참조·내장 Event·데이터 영역 변수·매핑을 로컬에서 검사한다. Google이 내보낸 실계정 백업이 아니며 실제 가져오기 파서나 태그 템플릿의 실행 결과를 보증하지 않는다.
- 실제 GTM 병합·게시, Tag Assistant, 동의 상태별 네트워크 점검, DebugView와 실시간 GA4 수신은 수행하지 않았다. [관리자 가이드](analytics.md)의 게시 전 절차에서 확인한다. 실계정에 검증용 이벤트를 임의 전송하지 않는다.
