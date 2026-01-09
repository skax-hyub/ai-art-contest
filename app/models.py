"""
Pydantic 데이터 모델 정의
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class SubmissionRequest(BaseModel):
    """제출 요청 모델"""
    team: int = Field(..., ge=1, le=4, description="팀 번호 (1-4)")
    subject: str = Field(..., pattern="^[A-F]$", description="대상자 (A-F)")
    slot: str = Field(..., description="슬롯 타입")
    text: str = Field(..., min_length=1, max_length=500, description="묘사 텍스트")


class StatusResponse(BaseModel):
    """상태 응답 모델"""
    team: int
    subject: str
    slots: dict[str, Optional[str]]  # slot -> text (없으면 None)
    is_complete: bool


class GenerateRequest(BaseModel):
    """이미지 생성 요청 모델"""
    team: int = Field(..., ge=1, le=4)
    subject: str = Field(..., pattern="^[A-F]$")
    index_no: int = Field(..., ge=1, le=6, description="초상화 번호 (1-6)")


class ImageInfo(BaseModel):
    """이미지 정보 모델"""
    id: int
    team: int
    subject: str
    index_no: int
    image_path: str
    created_at: datetime
    slack_sent: bool


class GalleryResponse(BaseModel):
    """갤러리 응답 모델"""
    team: int
    images: list[ImageInfo]
