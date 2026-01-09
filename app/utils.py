"""
유틸리티 함수 (QR 생성 등)
"""
import qrcode
from io import BytesIO
from pathlib import Path
from app.config import BASE_DIR


def generate_qr_code(url: str) -> BytesIO:
    """
    URL을 QR 코드로 변환하여 BytesIO 반환
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


def get_local_url(port: int = 8501) -> str:
    """
    로컬 실행 URL 반환
    """
    return f"http://localhost:{port}"
