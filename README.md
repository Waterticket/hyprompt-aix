# 킥로그

개인 전동킥보드의 기기 정보, 주간 점검, 배터리 교체 이력을 관리하는 로컬 웹앱입니다. `docs/kicklog-design.html`과 정적 시안을 기준으로 Flask·Jinja2·SQLite·SQLAlchemy로 구현했습니다. 로그인 없이 하나의 관리 공간에서 여러 기기를 관리합니다.

## 실행

### Docker로 실행

서버에 Docker Engine과 Compose 플러그인을 설치하고, Git으로 받은 프로젝트 루트에 `.env`와 `docker-compose.yaml`을 준비합니다. 저장소에는 예제만 포함하며, 서버의 실제 설정 파일은 Git에서 제외하므로 `git pull`로 덮어쓰지 않습니다. `compose.yaml`이 있으면 Docker가 우선 사용하므로 서버에서는 `docker-compose.yaml` 하나만 사용하세요.

```sh
# 최초 설정 시 예제를 복사한 뒤 서버에 맞게 편집
cp .env.example .env
cp docker-compose.yaml.example docker-compose.yaml

# 설정이 준비되어 있으면 실행
docker compose up -d
```

이미 준비한 서버 설정 파일이 있다면 복사 단계는 생략합니다. 예제의 `env_file: .env`는 서버의 환경 변수를 컨테이너에 전달하며, `pull_policy: build`는 `up -d`만으로 현재 소스를 빌드하게 합니다. 관련 동작은 [Docker Compose 공식 명세](https://compose-spec.github.io/compose-spec/05-services.html#pull_policy)를 참고하세요. 서버에서 직접 만드는 Compose 파일에도 두 설정과 `build: .`을 포함해야 합니다.

기본 접속 주소는 `http://서버주소:5000`입니다. `.env`에서 `KICKLOG_PORT`로 포트를 변경하고, 같은 서버의 리버스 프록시를 통할 때는 `KICKLOG_BIND_HOST=127.0.0.1`로 지정할 수 있습니다. DB는 첫 실행 때 자동 생성됩니다. 한글 PDF용 NanumGothic 글꼴은 이미지에 포함되어 있어 별도 설정이 필요 없습니다. Docker에서 `PDF_FONT_PATH`를 직접 지정한다면 컨테이너 내부 경로를 사용하세요. `.env` 파일 자체는 이미지에 포함되지 않습니다.

소스나 `.env`를 변경한 뒤에도 같은 명령으로 적용합니다.

```sh
git pull
docker compose up -d
```

SQLite DB와 자동 생성된 세션 키는 `kicklog-data` Docker 볼륨에 저장되며, 컨테이너 재생성이나 `docker compose down` 후에도 유지됩니다. 기존 로컬 `instance/`의 기록은 자동으로 가져오지 않으므로 Docker의 첫 실행은 빈 DB로 시작합니다. `docker compose down -v`는 저장된 기록까지 삭제하므로 주의하세요.

```sh
docker compose logs -f web   # 로그 확인
docker compose down          # 종료 (기록 유지)
docker compose up -d         # 다시 시작
```

5000번 포트를 다른 프로그램이 사용하면 서버 `.env`에 `KICKLOG_PORT=5001`을 지정하고 `docker compose up -d`로 적용합니다. 카카오 지도를 사용하면 접속 주소와 포트를 SDK 허용 도메인에도 등록하세요.

### Python으로 직접 실행

Python 3.11 이상을 사용합니다. 기존 `.venv`에는 실행과 테스트 의존성을 설치했습니다.

```sh
cd /Users/waterticket/aixweb
source .venv/bin/activate
pip install -r requirements.txt
flask --app app init-db
flask --app app run --host 127.0.0.1 --port 5000
```

브라우저에서 <http://127.0.0.1:5000>을 엽니다. 첫 실행은 기기 0대이며, 앱이 시연용 소유 기기나 점검 이력을 만들지 않습니다. DB와 세션 서명 키는 `instance/`에 생성됩니다. `init-db`는 누락 테이블 생성과 fixture 검증만 수행하므로 재실행해도 사용자 기록이 유지됩니다. 서버 재시작 때도 저장된 DB를 그대로 사용합니다. 로컬 단일 사용자 운영을 대상으로 합니다.

## PWA로 설치하기

별도 프런트엔드 빌드 없이 웹 앱 매니페스트, 앱 아이콘, 서비스 워커를 Flask에서 제공합니다. 설치한 앱은 독립 창으로 열립니다.

- Android·데스크톱 Chrome/Edge: 사이트에 접속한 뒤 브라우저의 설치 메뉴를 사용합니다. 브라우저가 설치 이벤트를 제공하면 화면 하단에 **킥로그 앱 설치** 버튼도 표시됩니다.
- iPhone·iPad: Safari에서 사이트를 열고 **공유 → 홈 화면에 추가**를 선택합니다. 앱 하단에도 안내가 표시됩니다.
- 실제 서버는 **HTTPS**로 접속해야 합니다. 개발용 `http://localhost`와 `http://127.0.0.1`은 예외입니다. 휴대폰에서 `http://서버IP:5000`으로 접속하면 PWA 기능이 활성화되지 않으므로, Docker 앞의 리버스 프록시 등에서 HTTPS를 제공하세요. [설치 조건과 브라우저 지원 범위](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable)를 참고하세요.

한 번 온라인으로 접속해 서비스 워커가 준비되면 오프라인에서도 앱 실행 시 연결 안내 화면을 볼 수 있습니다. 캐시에는 CSS·JavaScript·아이콘과 공통 오프라인 화면만 저장합니다. 기기·점검 기록, CSRF 토큰이 포함된 화면, PDF, 저장 요청은 캐시하지 않습니다. **기록 조회·저장은 서버 연결이 필요하며, 오프라인 저장·자동 동기화는 지원하지 않습니다.** 입력 중 연결이 끊긴 경우 현재 화면의 입력 내용은 유지하고 오프라인 제출을 막습니다. 화면을 닫거나 새로고침하면 미저장 입력은 복원하지 않습니다.

정적 파일과 오프라인 화면의 내용이 바뀌면 앱 시작 시 새 캐시 버전을 자동으로 생성합니다. 배포 후 서버를 재시작하고 열려 있는 킥로그 창·탭을 모두 닫았다가 다시 열면 준비된 업데이트가 적용됩니다. 작성 중인 폼을 보호하기 위해 업데이트가 강제로 화면을 새로고침하지 않습니다.

## 사용할 수 있는 기능

- 대시보드: 전체 활성 기기 수, 선택 기기의 최근 점검·다음 일정, 전체 기기의 이번 달 관리 기록 수.
- 내 킥보드: 등록·수정·선택·보관, 제조일·시리얼번호, 공식 배터리 사양 연결, 교체 이벤트·일정 관리.
- 정기점검: 4개 항목의 정상·이상·미확인 결과와 충격·침수 이력, 실제 점검일·메모·이미지 저장. JPEG·PNG·WebP를 최대 5장(한 장당 5MB, 2,000만 화소 이하) 첨부하며 미리보기·추가 선택·개별 삭제를 지원합니다. 저장한 사진은 점검기록 상세에서 원본을 확인할 수 있습니다. 이상 결과도 저장하며 폼 토큰으로 중복 전송을 방지합니다.
- 점검기록: 점검·배터리 교체 통합 조회, 기기·유형·기간·보관 여부 필터, 20건 단위 페이지, 당시 기기 정보 스냅샷, 정정 메모, 필터 전체 결과 한글 PDF 다운로드.
- 수리센터: ERICA 본관 테스트 장소 1건, 주소 복사·카카오맵 링크, Kakao 지도 SDK 연동과 실패 안내.
- 사고 신고: 기기 등록 없이 문자 신고 화면 이용, 사고 발생일·위치·메모와 사진 저장, 최근 사고 기록·원본 사진 조회. **119 신고** 버튼은 지정된 `sms:01012345678?body=…` 주소로 문자 앱을 열며 위치는 문자 앱에서 수정합니다. **점검 PDF A 보험사로 전송** 버튼은 “A 보험사로 PDF가 전송되었습니다.” 팝업만 표시하는 더미 기능입니다.
- 보험 가입: 하나손해보험 원데이 전동킥보드(PM) 보험의 가입안내·보장내용·가입예시·유의사항 아코디언과 하단 고정 가입 버튼. 가입 버튼은 “보험 가입 화면으로 이동합니다” 팝업만 표시합니다.
- 공통: 모바일 하단 메뉴, 키보드 포커스, 입력 오류 안내·입력값 유지, 미저장 이탈 안내, CSRF 보호, 저장 중 중복 클릭 차단.

정기점검 일정은 서울 날짜로 계산합니다. 조기 점검은 미래 일정을 완료하지 않으며, 지연 점검은 실제 점검일 이후의 첫 설정 요일로 다음 일정을 이동합니다. 과거 점검을 나중에 입력해도 최신 완료일이 뒤로 돌아가지 않습니다. 요일 변경은 이전 예정일을 변경 이력에 남깁니다.

저장 후 점검·교체 기록은 정정 메모로 보완합니다. 등록 당시의 초기 교체일은 기기 수정 폼에서 동일한 초기 이벤트를 수정하고 정정 이력을 남깁니다. 등록한 모든 기기는 목록에서 조회·관리하며, 점검·교체 기록을 PDF로 내보낼 수 있습니다.

점검 이미지는 점검 결과와 함께 SQLite에 저장되어 기존 DB 백업과 Docker 데이터 볼륨에 포함됩니다. 업데이트 후 앱을 시작하면 이미지용 테이블만 추가하며 기존 기록은 유지됩니다. 입력 오류나 저장 실패로 폼이 다시 표시되면 이미지를 다시 선택해야 합니다. 첨부 사진은 기록 상세에서 제공하며 PDF에는 포함하지 않습니다. 리버스 프록시를 사용한다면 점검 업로드 요청에 26MB 이상의 본문 크기를 허용하세요.

사고 사진도 SQLite에 저장하며 같은 형식·장수·용량 제한을 적용합니다. 사진 미리보기·추가 선택·개별 삭제를 지원하고, 저장한 사고 기록은 기기를 보관한 뒤에도 조회할 수 있습니다. 사고 사진 업로드에도 프록시 요청 본문 크기를 26MB 이상 허용하세요. 업데이트 시 사고 기록·사진 테이블은 자동 생성됩니다.

## 환경 설정

`.env.example`을 참고해 `.env`를 설정합니다. `.env`와 `instance/`는 버전관리에서 제외되어 있습니다.

```dotenv
KAKAO_MAP_JAVASCRIPT_KEY=
DATA_MODE=local_fixture
APP_TIMEZONE=Asia/Seoul
```

시간대와 자료 모드는 이번 설계에 따라 `Asia/Seoul`, `local_fixture`로 고정되어 있습니다. 선택적으로 `SECRET_KEY`를 지정할 수 있으며, 미지정 시 로컬 세션 서명 키를 `instance/.secret-key`에 안전한 파일 권한으로 생성합니다.

### 카카오 지도

1. `.env`의 `KAKAO_MAP_JAVASCRIPT_KEY`에 Kakao Developers의 JavaScript 키를 입력합니다.
2. 해당 키의 SDK 도메인에 `http://127.0.0.1:5000`과 필요 시 `http://localhost:5000`을 등록하고 지도 서비스 사용 설정을 확인합니다.
3. 서버를 재시작하고 수리센터 화면에서 확인합니다.

JavaScript 키만 수리센터 화면에 전달합니다. 브라우저용 키이므로 페이지에서 보일 수 있으며 REST·Admin 키를 입력하면 안 됩니다. 실제 키가 없는 현재 상태에서도 주소·외부 지도는 사용할 수 있습니다. 주소 변환 위치는 ‘캠퍼스 주소 기준’이며 본관의 정확한 위치로 표시하지 않습니다. 내 위치는 버튼 클릭 때만 요청하고 정확한 목적지 좌표가 미확인되어 거리 수치는 표시하지 않습니다.

SDK 구현은 [Kakao 공식 주소 변환 예제](https://apis.map.kakao.com/web/sample/addr2coord/)를 따릅니다. 실제 키·도메인 인증은 사용자의 설정 후 확인해야 합니다.

### 한글 PDF

ReportLab으로 PDF를 생성하며 한글 TrueType 글꼴을 포함합니다. 현재 macOS에서는 기본 설치된 AppleGothic을 사용합니다. 다른 환경에서는 한글 TTF 글꼴을 설치하고 `.env`에 경로를 지정하세요.

```dotenv
PDF_FONT_PATH=/absolute/path/to/NanumGothic.ttf
```

글꼴을 찾지 못하면 PDF 다운로드 화면에서 설정 안내를 표시합니다. PDF에는 필터 범위 전체 기록, 실제 발생일과 서울 입력시각, 항목별 결과·확인 기준·정책 버전, 선택한 경우 발견 사항·관리 메모가 포함되며, 정정 메모는 항상 원본과 함께 포함됩니다.

## 보험 상품 안내

`/insurance`에서 하나손해보험의 [공식 상품 페이지](https://m.hanainsure.co.kr/honeQ/product/kickboard/kickboardIntro)를 참고한 내용을 제공합니다. `app/services/insurance.py`에 2026-12-02 확인 기준의 상품 정보를 보관하며 실시간 조회나 보험료 견적 API는 연동하지 않습니다. 상품이 바뀌면 해당 파일의 정보와 확인일을 함께 갱신하세요. 보험료 1,480원과 담보별 가입금액은 공식 페이지의 가입예시입니다. 가입 버튼은 팝업으로 마무리하며 실제 보험 가입이나 외부 페이지 이동은 하지 않습니다.

## 공식 자료

`data/`의 JSON 3종은 읽기 전용 fixture입니다. 앱은 외부 API로 배터리·리콜을 실시간 조회하지 않습니다.

- `battery_catalog.json`: Xiaomi M365 제조사 공개 표준 사양 1건. 사용자가 정확한 카탈로그 항목을 선택했을 때 연결합니다.
- `recalls.json`: M365 일부 생산분의 접이식 구조 나사 결함에 대한 과거 프랑스 공식 리콜 공지 1건. 모델 일치는 후보 안내이며 개별 대상 여부나 한국 적용을 확정하지 않습니다.
- `repair_centers.json`: 한양대학교 ERICA 본관 주소 1건. 실제 수리센터·제휴 업체가 아닌 테스트 장소입니다. 전화·영업시간·정확한 좌표는 미확인입니다.

각 항목의 공식 출처와 확인일을 화면에 표시합니다. fixture가 손상되면 해당 자료만 이용 불가로 안내하고 기기 등록·점검은 유지합니다. 사용자 이력은 별도 SQLite에 저장합니다.

## 검증

```sh
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

테스트는 격리된 임시 DB를 사용합니다. 서버 재시작·fixture 재검증 후 기록 유지, 다기기 선택·스냅샷, 결과 집계·중복 저장, 서울 자정·지연·과거 입력 일정, 교체·보관·필터, 다중 페이지 한글 PDF, CSRF·저장 실패 복구를 검증합니다.

브라우저 검수를 재실행하려면 Playwright와 Chrome이 설치된 환경에서 별도 터미널로 실행합니다. 전용 검수 서버는 `tmp/browser-qa.db`를 초기화하며 사용자 DB는 변경하지 않습니다. 기본 앱 서버도 5000번 포트에 실행한 상태에서 진행하세요.

```sh
.venv/bin/python tests/run_browser_server.py
# 다른 터미널에서; 프로젝트 루트 기준
node tests/browser.cjs
# Playwright가 별도 위치에 설치되어 있으면 PLAYWRIGHT_MODULE_PATH로 모듈 경로 지정
```

PWA 브라우저 검수는 별도 빈 DB로 실행한 서버에서 진행하세요. 기기를 1대 등록하므로 실제 사용자 서버를 대상으로 실행하지 않습니다.

```sh
# 터미널 1: 메모리 DB를 사용하는 전용 서버 (종료하면 검수 기록 삭제)
.venv/bin/python -c "from app import create_app; create_app({'SQLALCHEMY_DATABASE_URI':'sqlite:///:memory:', 'KAKAO_MAP_JAVASCRIPT_KEY':''}).run(host='127.0.0.1', port=5087)"
# 터미널 2: Playwright와 Chrome 필요
node tests/pwa_browser.cjs
# 다른 전용 서버 주소는 KICKLOG_QA_URL로 지정
```

매니페스트와 Chromium 설치 조건, 서비스 워커 등록·캐시 정리, 오프라인 이동·재시도, 입력 유지·온라인 복구 후 저장, 설치 이벤트, iOS 안내와 화면 너비를 검증합니다. 설치 이벤트와 iOS 환경은 모의 검사이므로 실제 OS의 설치 창과 홈 화면 실행은 각 기기에서 추가로 확인하세요.

이미지 첨부 브라우저 검수는 `.venv/bin/python tests/run_inspection_images_server.py`로 전용 서버를 실행하고 다른 터미널에서 `node tests/inspection_images_browser.cjs`를 실행하세요. 서버는 전용 `tmp/inspection-images-qa.db`만 초기화합니다. 추가 선택·개별 삭제·형식/용량/장수 제한·저장 후 원본 보기와 390/768/1440px 레이아웃을 검증하며 스크린샷은 `tmp/inspection-images-*.png`에 저장합니다.

사고 신고 브라우저 검수는 다음 전용 서버를 실행한 뒤 다른 터미널에서 `node tests/accidents_browser.cjs`로 진행합니다. 문자 링크·보험사 더미 팝업·사진 추가/삭제/저장·최근 기록과 320/390/768/1440px 화면을 검증합니다. 문자 앱 자체의 실행은 실제 휴대폰에서 확인하세요.

```sh
.venv/bin/python -c "from app import create_app; create_app({'SQLALCHEMY_DATABASE_URI':'sqlite:///:memory:', 'KAKAO_MAP_JAVASCRIPT_KEY':''}).run(host='127.0.0.1', port=5094, threaded=False)"
```

브라우저 검수 증거는 `output/qa/`에 있습니다. 데스크톱 1440px, 태블릿 768px, 모바일 390px에서 8개 화면씩 확인했습니다. 지도 성공 응답과 SDK 실패는 모의 SDK로 검증했으며 실제 유효 키로 인증하는 검증은 남아 있습니다. 자세한 완료 기준별 결과는 `docs/verification.html`을 확인하세요.

## 코드 구조

```text
app/
  __init__.py       앱 팩토리·환경 설정·CSRF·DB 초기화·오류 처리
  models.py         기기·일정·점검·교체·정정·일정변경 모델
  routes.py         화면과 저장·필터·PDF 라우트
  pwa.py            설치 매니페스트·오프라인 화면·서비스 워커·캐시 버전
  services/core.py  서울 날짜·일정·결과 집계·자료 검증·기록 조회
  services/pdf.py   한글 PDF 생성
  templates/       Jinja2 화면
  static/          시안 기반 CSS·브라우저 동작·Kakao 연동
```

Flask 앱 구성은 [Flask 공식 앱 팩토리 패턴](https://flask.palletsprojects.com/en/stable/patterns/appfactories/)을 따릅니다.
