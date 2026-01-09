"""
Slack 웹훅 및 파일 업로드 서비스
"""
import requests
from pathlib import Path
from typing import Optional
from app.config import SLACK_WEBHOOK_URL, SLACK_BOT_TOKEN


def send_to_slack_webhook(message: str, image_path: Optional[Path] = None) -> bool:
    """
    Slack Incoming Webhook으로 메시지 전송
    Webhook은 이미지 첨부를 직접 지원하지 않으므로, 이미지가 있으면 URL만 전송
    """
    if not SLACK_WEBHOOK_URL:
        print("SLACK_WEBHOOK_URL not configured")
        return False
    
    try:
        payload = {
            "text": message
        }
        
        # Webhook은 이미지 첨부를 직접 지원하지 않음
        # 대신 이미지가 있으면 메시지에 언급만 추가
        if image_path and image_path.exists():
            payload["text"] = f"{message}\n(이미지 생성 완료: {image_path.name})"
        
        response = requests.post(
            SLACK_WEBHOOK_URL,
            json=payload,
            timeout=10
        )
        
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending to Slack webhook: {e}")
        return False


def upload_file_to_slack(file_path: Path, channel: str = "#general", initial_comment: str = "") -> bool:
    """
    Slack files.upload API로 파일 업로드 (Bot Token 필요)
    """
    if not SLACK_BOT_TOKEN:
        return False
    
    if not file_path.exists():
        return False
    
    try:
        url = "https://slack.com/api/files.upload"
        headers = {
            "Authorization": f"Bearer {SLACK_BOT_TOKEN}"
        }
        
        with open(file_path, "rb") as f:
            files = {"file": f}
            data = {
                "channels": channel,
                "initial_comment": initial_comment
            }
            
            response = requests.post(
                url,
                headers=headers,
                files=files,
                data=data,
                timeout=30
            )
        
        result = response.json()
        return result.get("ok", False)
    except Exception as e:
        print(f"Error uploading file to Slack: {e}")
        return False


def send_portrait_to_slack(team: int, index_no: int, image_path: Optional[Path] = None) -> bool:
    """
    초상화를 Slack에 공유하는 메인 함수
    조/번호만 표시, 이름/힌트 없음
    """
    message = f"🎨 {team}조 – 초상화 #{index_no}"
    
    # Bot Token이 있으면 파일 업로드 시도
    if SLACK_BOT_TOKEN and image_path:
        success = upload_file_to_slack(image_path, initial_comment=message)
        if success:
            return True
    
    # Webhook으로 메시지만 전송
    return send_to_slack_webhook(message, image_path)
