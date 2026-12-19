# 아티클 카테고리 시스템

대표 분류 `category`는 공개·초안 Markdown 및 `content/legacy-articles.json`의 각 기존 HTML 항목에 필수입니다. 식별자·한국어 표시 이름·표시 순서는 [scripts/categories.py](../scripts/categories.py)의 `CATEGORIES`에서만 관리합니다. 문자열이 아니거나 허용 목록에 없는 값, 누락된 값은 빌드 전에 거부합니다.

태그는 글의 세부 주제를 한글로 적습니다. 고정 허용 목록은 없습니다. 같은 개념은 기존 원고와 표기·띄어쓰기를 맞추고 세부 주제가 다른 표현은 구분합니다. [관련 글 자동 추천](article-recommendations.md)은 직접적인 주제 연관성을 우선하며, 후보가 부족하면 같은 카테고리, 연관 카테고리, 나머지 공개 글 순으로 최대 3개를 고릅니다. 기존 `related` 값은 무시합니다.

## 현재 8개 카테고리

| 식별자 | 표시 이름 | 본문의 핵심 질문과 분류 기준 |
| --- | --- | --- |
| match-analysis | 경기 분석 | 특정 실제 경기의 전개·전술·결과 해설 |
| boxing-technique | 복싱 기술 | 개별 펀치·방어·스텝·호흡 등 동작의 수행과 교정 |
| exercise-science | 운동과학 | 에너지 소모·생리학·역학·신체 적응과 운동 효과의 과학적 해석 |
| boxing-beginners | 복싱 입문 | 첫 수업·장비·체육관 선택·코치와의 소통·입문 준비 |
| combat-culture | 격투기 문화 | 격투기와 영화·만화·게임 등 대중문화·문화적 표현의 연결 |
| workout-programs | 운동 실전 연구소 | 운동 일정·운동 방식 비교와 선택·챌린지·훈련 전략·실행 계획 |
| weight-management | 다이어트·체중 관리 | 체중 감량·유지 전략, 식사·생활습관 선택, 정체기·체성분 관리 |
| combat-history | 격투기 역사 | 역사적 인물·사건·기술·제도의 시대적 맥락과 유산 |

제목에 '다이어트'가 있다는 이유만으로 옮기지 않습니다. 같은 운동도 원리 해석이면 운동과학, 조건별 실행 계획이면 운동 실전 연구소, 감량·체성분 관리 의사결정이면 체중 관리입니다. 요일은 편집 주제의 참고이며 실제 글의 중심 질문을 대신하지 않습니다.

## 화면 동작과 출력 계약

- `/articles/index.html`은 기존 HTML과 Markdown 공개 글을 합쳐 최초 게시일 내림차순으로 보여 줍니다. 같은 날에는 `published_time` 내림차순, 시각까지 같으면 URL 내림차순입니다. 시간 생략 시 정렬에만 `00:00:00`을 사용합니다. 수정일은 순서에 영향을 주지 않습니다.
- 기존 공개 글 102개는 main에 글이 처음 추가된 PR 100개의 GitHub `createdAt`을 한국시간으로 변환했습니다. 기존 게시일과 모두 일치했습니다. Markdown은 원고에, 기존 HTML은 `content/legacy-articles.json`에 시각을 저장합니다. PR 생성 시각은 실제 배포 시각과 다를 수 있습니다.
- 필터는 일반 HTML 링크입니다. Tab과 Enter로 이동하며 현재 목록은 `aria-current="page"`로 표시합니다. JavaScript 없이도 전체 보기와 8개 분류를 오갈 수 있습니다.
- 전체 목록과 각 카테고리는 10개씩 나눕니다. 첫 페이지 주소는 유지하고 2페이지부터 `/articles/page/2/` 또는 `/articles/boxing-technique/page/2/`처럼 생성합니다. 필터를 선택하면 해당 목록의 첫 페이지로 이동합니다.
- 글이 10개를 넘으면 이전·다음 링크와 현재 페이지 주변의 번호를 최대 5개 표시합니다. 각 페이지는 고유 제목·설명·canonical을 가지며 두 사이트맵에 포함됩니다.
- `/articles/<category>/`는 같은 정렬과 카드 디자인을 사용하며 고유 제목, 소개문, canonical과 글 수를 제공합니다. 소개문은 `scripts/categories.py`에서 관리합니다. 두 사이트맵의 목록별 lastmod는 [공개 글의 최근 수정 시점](publishing.md)을 따릅니다. 빈 분류는 준비 중 안내와 noindex를 표시하고 사이트맵에서 제외합니다.
- 홈과 목록 카드에 대표 카테고리를 표시합니다. 홈은 [카테고리별 최신 글 순환](home-article-rotation.md)으로 표시 수를 제한하고, 목록은 전체 공개 글을 유지합니다. 빌드는 루트 `index.html`을 덮어쓰지 않으며 보호 HTML 원본을 보존합니다.
- Markdown 상세 페이지에는 대표 카테고리·기존 태그·전체 목록 링크를 표시합니다. 기존 HTML 상세 페이지는 원본 그대로 배포합니다.
- 생성 결과는 기존과 동일한 `dist/`에만 작성합니다. 글 URL·canonical·작성/수정일·사이트맵 계약과 초안 비공개 정책을 유지합니다. 분류별 URL이나 별도 사이트맵 항목은 생성하지 않습니다.

## 검증 명령

```powershell
python scripts/check_changes.py
python -m unittest discover -s tests -v
python scripts/build.py
python scripts/validate.py
```

Windows의 보호 파일이 CRLF로 체크아웃된 경우 [게시 운영](publishing.md)의 임시 LF 복제본 절차를 사용합니다. 보호 파일과 해시는 수정하지 않습니다.

화면 회귀 검사는 선택 의존성인 Playwright·Chromium 설치 환경에서 실행합니다. 필수 빌드 의존성이나 워크플로는 추가하지 않습니다.

```powershell
$env:RUN_BROWSER_TESTS = '1'
# 필요하면 저장소 밖 경로에 실제 화면 스크린샷을 보관합니다.
$env:QA_OUTPUT_DIR = '<저장소 밖 QA 폴더>'
python -m unittest discover -s tests -p '*browser.py' -v
```

기존 이미지 반응형 검사에 더해 실제 빌드 결과의 8개 필터·빈 결과·키보드·선택 상태·독립 주소 이동과 뒤로 가기·JavaScript 비활성 목록을 검증합니다. 홈·목록·상세는 360/390/1440px에서 가로 넘침과 이미지 로드를 검사합니다. 체중 관리 분류는 임시 빈 상태와 테스트 원고가 있는 상태를 모두 확인합니다. 기존 이미지 테스트의 과거 CSS 비교에는 새 카테고리 UI 스타일을 양쪽에 동일 적용하여, 라벨 추가에 따른 카드 자연 높이와 기존 이미지 크기 규칙을 구분합니다.

여러 원고를 변경한 PR은 전체 빌드 결과에서 홈·전체 목록·카테고리·상세 페이지를 함께 확인합니다. [검토 아티팩트 실행 방법](content-authoring.md#검토와-게시)을 참고하세요. JavaScript를 끄고도 분류와 페이지 링크로 이동할 수 있어야 하며 검증용 초안은 공개되지 않아야 합니다.
