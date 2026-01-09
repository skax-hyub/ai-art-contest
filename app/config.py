"""
환경변수 로드 및 설정 관리
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 프로젝트 루트 디렉토리
BASE_DIR = Path(__file__).parent.parent

# .env 파일 로드
# NOTE: 기본값(override=False)에서는 이미 설정된 OS 환경변수가 있으면 .env 값으로 덮어쓰지 않습니다.
# 로컬 개발/운영 편의상 .env 값을 우선 적용합니다.
load_dotenv(BASE_DIR / ".env", override=True)

# Slack 설정
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")  # files.upload용 (선택)

# 관리자 설정
ADMIN_CODE = os.getenv("ADMIN_CODE", "admin123")

# 이미지 생성 API 설정
IMAGE_API_KEY = os.getenv("IMAGE_API_KEY", "")
IMAGE_API_URL = os.getenv("IMAGE_API_URL", "")
IMAGE_API_MODEL = os.getenv("IMAGE_API_MODEL", "")  # 선택사항: API별 모델명
# gpt-image-1 (Responses API) 기본 권장값: 1024x1024
IMAGE_API_SIZE = os.getenv("IMAGE_API_SIZE", "1024x1024")

# 데이터 디렉토리
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "app.db"
IMAGES_DIR = DATA_DIR / "images"

# 디렉토리 생성
DATA_DIR.mkdir(exist_ok=True)
IMAGES_DIR.mkdir(exist_ok=True)

# 팀 및 대상자 설정
TEAMS = [1, 2, 3, 4]
SUBJECTS = ["A", "B", "C", "D", "E", "F"]
SLOTS = ["hair", "eyes", "mouth_expression", "overall_vibe", "attitude_feel"]

# 스타일 프롬프트 고정값
GHIBLI_STYLE_PROMPT = "Ghibli-like, cute, warm, soft, animated character portrait"
