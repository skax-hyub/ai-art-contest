# 팀빌딩 게임 MVP

조원 초상화 묘사를 수집하고 지브리풍 애니메이션 스타일 초상화 이미지를 생성하여 Slack에 공유하는 팀빌딩 게임입니다.

## 🎯 주요 기능

- **4개 조, 조당 6명** 구성
- **모바일 QR 접속** 지원
- **5개 슬롯**으로 묘사 수집 (머리, 눈, 입/표정, 전체 분위기, 태도/느낌)
- **감정 보호**: 부적절한 표현 자동 필터링/순화
- **이미지 생성**: 지브리풍/귀여운 애니메이션 스타일 초상화 생성
- **Slack 자동 공유**: 생성 완료 시 Slack 채널에 자동 전송

## 📁 프로젝트 구조

```
team-building/
├── app/
│   ├── streamlit_app.py      # 사용자 입력 UI
│   ├── api_server.py         # FastAPI 엔드포인트
│   ├── db.py                 # SQLite 연결/CRUD
│   ├── models.py             # Pydantic/데이터 모델
│   ├── prompt_guard.py       # 프롬프트 방어 로직
│   ├── image_service.py      # 이미지 생성 서비스
│   ├── slack_service.py      # Slack webhook 업로드
│   ├── config.py             # 환경변수 로드
│   └── utils.py              # QR 생성 등 유틸
├── data/
│   ├── app.db                # SQLite (자동 생성)
│   └── images/               # 생성된 이미지 저장
├── .env.example
└── README.md
```

## 🚀 실행 방법

### 1. 환경 설정

Python 3.12 이상이 필요합니다.

```bash
# 가상환경 생성 (권장)
python -m venv venv

# 가상환경 활성화
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 패키지 설치
pip install -r requirements.txt
```

### 2. 환경변수 설정

`env.example`을 복사하여 `.env` 파일을 생성하고 필요한 값들을 설정하세요:

```bash
# Windows:
copy env.example .env
# macOS/Linux:
cp env.example .env
```

`.env` 파일 내용:
```env
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
SLACK_BOT_TOKEN=xoxb-your-bot-token  # 선택사항
ADMIN_CODE=admin123
IMAGE_API_KEY=your-api-key  # 선택사항 (없으면 더미 이미지)
IMAGE_API_URL=https://api.example.com/v1/images/generations
```

### 3. FastAPI 서버 실행

**프로젝트 루트(`team-building/`)에서** 터미널 1에서:

```bash
python -m uvicorn app.api_server:app --reload --port 8000
```

또는:

```bash
uvicorn app.api_server:app --reload --port 8000
```

서버가 `http://localhost:8000`에서 실행됩니다.

### 4. Streamlit 앱 실행

**프로젝트 루트(`team-building/`)에서** 터미널 2에서:

```bash
streamlit run app/streamlit_app.py --server.port 8501
```

**중요**: 반드시 프로젝트 루트 디렉토리에서 실행해야 합니다. `app/` 디렉토리 안에서 실행하면 모듈을 찾을 수 없습니다.

브라우저에서 `http://localhost:8501`로 접속하거나, QR 코드를 생성하여 모바일에서 접속할 수 있습니다.

### 5. API 엔드포인트 확인

FastAPI 문서: `http://localhost:8000/docs`

## 📱 사용 방법

### 참가자

1. QR 코드를 스캔하여 접속
2. 팀(1~4), 대상자(A~F), 슬롯(5개 중 1개) 선택
3. 묘사 텍스트 입력
4. 제출 버튼 클릭

### 관리자

1. 사이드바에서 관리자 코드 입력 (`ADMIN_CODE` 환경변수 값)
2. 팀 상태 조회
3. 대상자 선택 후 초상화 번호(1~6) 지정하여 이미지 생성
4. 생성된 이미지는 자동으로 Slack에 전송됩니다

## 🔧 API 엔드포인트

- `POST /submit`: 묘사 제출
  ```json
  {
    "team": 1,
    "subject": "A",
    "slot": "hair",
    "text": "긴 갈색 머리"
  }
  ```

- `GET /status?team=1`: 팀 상태 조회

- `POST /generate`: 이미지 생성
  ```json
  {
    "team": 1,
    "subject": "A",
    "index_no": 1
  }
  ```

- `GET /gallery?team=1`: 갤러리 조회

## 🛡️ 감정 보호 기능

`prompt_guard.py`에서 다음을 자동으로 처리합니다:

- **금지 키워드 제거**: 비하, 욕설, 체형 관련, 나이 관련, 조롱 표현 등
- **순화 매핑**: 부적절한 표현을 따뜻한 표현으로 변환
- **최종 프롬프트**: 항상 존중하고 따뜻한 톤으로 합성

## 🎨 이미지 생성

- **더미 모드**: 이미지 API가 설정되지 않으면 PIL로 텍스트가 포함된 placeholder 이미지 생성
- **API 모드**: `IMAGE_API_KEY`와 `IMAGE_API_URL`이 설정되면 외부 API 호출
- 생성된 이미지는 `data/images/`에 저장됩니다

## 📦 필요한 패키지

`requirements.txt` 파일이 없으면 다음 패키지를 설치하세요:

```bash
pip install fastapi uvicorn streamlit pydantic python-dotenv qrcode[pil] pillow requests
```

또는 `requirements.txt` 생성:

```txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
streamlit==1.28.1
pydantic==2.5.0
python-dotenv==1.0.0
qrcode[pil]==7.4.2
pillow==10.1.0
requests==2.31.0
```

## 🔒 보안

- 관리자 화면은 `ADMIN_CODE` 환경변수로 보호됩니다
- 프로덕션 환경에서는 추가적인 인증/권한 관리가 필요합니다

## 📝 라이센스

이 프로젝트는 MVP 목적으로 작성되었습니다.
