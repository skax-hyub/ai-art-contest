"""
FastAPI 서버 엔드포인트
"""
import logging
import traceback
from fastapi import FastAPI, HTTPException, Query
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.models import (
    SubmissionRequest,
    StatusResponse,
    GenerateRequest,
    ImageInfo,
    GalleryResponse
)
from app import db
from app.prompt_guard import build_prompt
from app.image_service import generate_image
from app.slack_service import send_portrait_to_slack
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("team-building")

app = FastAPI(title="Team Building Game API")

# CORS 설정 (Streamlit에서 호출 가능하도록)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """서버 시작 시 DB 초기화"""
    db.init_db()


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """
    예기치 못한 예외 로깅 (500 원인 추적용)
    """
    logger.error("Unhandled exception on %s %s: %s", request.method, request.url, exc, exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error (see server logs)"})


@app.post("/submit")
async def submit_description(request: SubmissionRequest):
    """
    묘사 제출 엔드포인트
    """
    success = db.upsert_submission(
        team=request.team,
        subject=request.subject,
        slot=request.slot,
        text=request.text
    )
    
    if not success:
        raise HTTPException(status_code=400, detail="Invalid slot or submission failed")
    
    return {"status": "success", "message": "제출되었습니다"}


@app.get("/status")
async def get_status(team: int = Query(..., ge=1, le=4)):
    """
    팀 상태 조회 엔드포인트
    """
    status_list = db.get_team_status(team)
    return {"team": team, "subjects": status_list}


@app.get("/status/{subject}")
async def get_subject_status(subject: str, team: int = Query(..., ge=1, le=4)):
    """
    특정 대상자 상태 조회
    """
    if subject not in ["A", "B", "C", "D", "E", "F"]:
        raise HTTPException(status_code=400, detail="Invalid subject. Must be A-F")
    status = db.get_subject_status(team, subject)
    return StatusResponse(**status)


@app.post("/generate")
async def generate_portrait(request: GenerateRequest):
    """
    이미지 생성 엔드포인트
    """
    # 대상자의 슬롯 데이터 조회
    status = db.get_subject_status(request.team, request.subject)
    
    if not status["is_complete"]:
        missing_slots = [slot for slot, text in status["slots"].items() if not text]
        raise HTTPException(
            status_code=400,
            detail=f"슬롯이 모두 채워지지 않았습니다. 누락: {', '.join(missing_slots)}"
        )
    
    # 프롬프트 생성
    prompt = build_prompt(
        team=request.team,
        subject=request.subject,
        slots_data=status["slots"]
    )
    
    # 이미지 생성
    image_path = generate_image(
        prompt=prompt,
        team=request.team,
        subject=request.subject,
        index_no=request.index_no
    )
    
    if not image_path:
        raise HTTPException(status_code=500, detail="이미지 생성 실패")
    
    # DB에 저장
    image_id = db.save_image(
        team=request.team,
        subject=request.subject,
        index_no=request.index_no,
        image_path=str(image_path)
    )
    
    if not image_id:
        raise HTTPException(status_code=500, detail="이미지 저장 실패")
    
    # Slack 전송
    slack_success = send_portrait_to_slack(
        team=request.team,
        index_no=request.index_no,
        image_path=image_path
    )
    
    if slack_success:
        db.mark_slack_sent(image_id)
    
    return {
        "status": "success",
        "image_path": str(image_path),
        "slack_sent": slack_success,
        "prompt": prompt
    }


@app.get("/gallery")
async def get_gallery(team: int = Query(..., ge=1, le=4)):
    """
    갤러리 조회 엔드포인트
    """
    images = db.get_gallery(team)
    
    image_list = []
    for img in images:
        created_at = img["created_at"]
        # SQLite의 datetime 문자열을 datetime 객체로 변환
        if isinstance(created_at, str):
            try:
                created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            except:
                # ISO 형식이 아니면 그대로 사용
                pass
        
        image_list.append(
            ImageInfo(
                id=img["id"],
                team=img["team"],
                subject=img["subject"],
                index_no=img["index_no"],
                image_path=img["image_path"],
                created_at=created_at,
                slack_sent=bool(img["slack_sent"])
            )
        )
    
    return GalleryResponse(team=team, images=image_list)


@app.get("/health")
async def health_check():
    """헬스 체크"""
    return {"status": "ok"}
