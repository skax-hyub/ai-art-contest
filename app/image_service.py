"""
이미지 생성 서비스 추상화
외부 API 호출 방식으로 추상화하여 나중에 모델 교체 가능
"""
from pathlib import Path
from typing import Optional
import base64
import traceback
from PIL import Image, ImageDraw, ImageFont
from app.config import IMAGE_API_KEY, IMAGE_API_URL, IMAGE_API_MODEL, IMAGE_API_SIZE, IMAGES_DIR

def _normalize_gpt_image_1_size(size: str) -> str:
    """
    gpt-image-1 (Responses API) 지원 size로 보정
    - Supported: 1024x1024, 1024x1536, 1536x1024, auto
    """
    supported = {"1024x1024", "1024x1536", "1536x1024", "auto"}
    if not size:
        return "1024x1024"
    s = str(size).strip().lower()
    if s in supported:
        return s
    # 흔한 오타/구버전 값 보정
    if s in {"512x512", "256x256"}:
        return "1024x1024"
    return "1024x1024"


def generate_image_dummy(prompt: str, output_path: Path) -> bool:
    """
    더미 이미지 생성 (MVP용)
    PIL로 텍스트가 포함된 placeholder 이미지 생성
    """
    try:
        # 기본은 512x512, IMAGE_API_SIZE가 있으면 맞춰 생성 (예: 1024x1024)
        width, height = 512, 512
        try:
            normalized = _normalize_gpt_image_1_size(IMAGE_API_SIZE)
            if normalized != "auto" and "x" in normalized:
                w, h = normalized.split("x", 1)
                width, height = int(w), int(h)
        except Exception:
            width, height = 512, 512

        img = Image.new("RGB", (width, height), color=(240, 248, 255))
        draw = ImageDraw.Draw(img)
        
        # 기본 폰트 사용
        try:
            font = ImageFont.truetype("arial.ttf", 24)
        except:
            font = ImageFont.load_default()
        
        # 프롬프트를 여러 줄로 나누기
        # NOTE: 기본 폰트는 유니코드(한글 등) 렌더링에서 예외가 날 수 있어,
        # 더미 이미지는 안전하게 ASCII로만 표시(실패 방지).
        safe_prompt = prompt.encode("ascii", errors="ignore").decode("ascii")
        if not safe_prompt.strip():
            safe_prompt = "portrait prompt (non-ascii omitted)"

        words = safe_prompt.split()
        lines = []
        current_line = ""
        
        for word in words:
            if len(current_line + word) < 40:
                current_line += word + " "
            else:
                lines.append(current_line.strip())
                current_line = word + " "
        if current_line:
            lines.append(current_line.strip())
        
        # 텍스트 그리기
        y = 50
        for line in lines[:10]:  # 최대 10줄
            try:
                draw.text((20, y), line, fill=(50, 50, 50), font=font)
            except Exception:
                # 폰트/인코딩 문제로 실패해도 더미 생성이 전체 실패하지 않도록 무시
                pass
            y += 35
        
        # 하단에 스타일 표시
        try:
            draw.text((20, max(0, height - 62)), "Ghibli-style Portrait", fill=(100, 150, 200), font=font)
        except Exception:
            pass
        
        img.save(output_path)
        return True
    except Exception as e:
        print(f"Error generating dummy image: {e}")
        return False


def generate_image_api(prompt: str, output_path: Path) -> bool:
    """
    OpenAI Responses API 기반 이미지 생성 (텍스트 모델 + image_generation tool)
    - Endpoint: POST /v1/responses  (SDK 내부에서 경로를 붙임)
    - response.output 중 type=="image_generation_call" 인 항목의 result가 base64
      예) image_base64 = [o.result for o in response.output if o.type=="image_generation_call"][0]
    - base64 decode 후 PNG로 저장
    """
    if not IMAGE_API_KEY or not IMAGE_API_URL:
        return False
    
    try:
        # OpenAI 공식 SDK 사용 (주의: IMAGE_API_URL은 base_url로 https://api.openai.com/v1 만)
        from openai import OpenAI

        base_url = IMAGE_API_URL.rstrip("/")
        # 실수로 /responses까지 넣은 경우를 방어적으로 제거
        if base_url.endswith("/responses"):
            base_url = base_url[: -len("/responses")]

        client = OpenAI(api_key=IMAGE_API_KEY, base_url=base_url)

        # NOTE:
        # openai SDK (예: 1.109.1)에서 responses.create(...) 시그니처에 size 인자가 없습니다.
        # 또한 실제 OpenAI Responses API에서 top-level "size"를 보내면 400(Unknown parameter: 'size')가 날 수 있습니다.
        # 따라서 이미지 생성 도구(image_generation) 설정으로 size를 전달합니다.
        #
        # IMPORTANT:
        # gpt-image-1을 responses의 top-level model로 직접 호출하지 않습니다.
        # top-level model은 텍스트 모델(예: gpt-4o-mini, gpt-5)을 사용하고,
        # image_generation tool을 강제 호출하여 base64 이미지를 받습니다.
        # 1차 시도: IMAGE_API_MODEL(환경변수) 우선, 없으면 gpt-4o-mini
        primary_model = (IMAGE_API_MODEL or "gpt-4o-mini").strip()
        response = None
        try:
            response = client.responses.create(
                model=primary_model,
                input=prompt,
                tools=[{"type": "image_generation", "size": _normalize_gpt_image_1_size(IMAGE_API_SIZE)}],
                tool_choice={"type": "image_generation"},
            )
        except Exception as e:
            # 흔한 케이스: gpt-4.1-mini는 조직 인증 필요 → 403 PermissionDenied
            # env에 gpt-4.1-mini가 남아있어도 자동으로 gpt-4o-mini로 재시도해서 운영을 막지 않도록 함
            msg = str(e)
            if "Verify Organization" in msg or "must be verified" in msg or "gpt-4.1-mini" in msg:
                fallback_model = "gpt-4o-mini"
                print(f"Primary model '{primary_model}' not usable (403). Retrying with '{fallback_model}'...")
                response = client.responses.create(
                    model=fallback_model,
                    input=prompt,
                    tools=[{"type": "image_generation", "size": _normalize_gpt_image_1_size(IMAGE_API_SIZE)}],
                    tool_choice={"type": "image_generation"},
                )
            else:
                raise

        # 지정된 추출 규칙:
        # response.output 중 type=="image_generation_call" 인 항목의 result가 base64
        image_base64 = None
        try:
            image_base64 = [
                o.result for o in response.output if getattr(o, "type", None) == "image_generation_call"
            ][0]
        except Exception:
            # dict 형태로 접근 가능한 경우 대비
            try:
                payload_dict = response.model_dump() if hasattr(response, "model_dump") else response
                image_base64 = [
                    o["result"] for o in payload_dict.get("output", []) if o.get("type") == "image_generation_call"
                ][0]
            except Exception as e:
                print(f"OpenAI response parse error: {e}")
                return False

        if not image_base64:
            print("OpenAI response missing image_base64")
            return False

        image_bytes = base64.b64decode(image_base64)
        output_path.write_bytes(image_bytes)
        return True

    except ImportError:
        print("openai package not installed; falling back to dummy image")
        return False
    except Exception as e:
        print(f"OpenAI API error: {type(e).__name__}: {e}, falling back to dummy image")
        print(traceback.format_exc())
        return False


def generate_image(prompt: str, team: int, subject: str, index_no: int) -> Optional[Path]:
    """
    이미지 생성 메인 함수
    API가 설정되어 있으면 API 사용, 없으면 더미 이미지 생성
    
    Returns:
        생성된 이미지 파일 경로 또는 None
    """
    # 파일명: team{team}_subject{subject}_no{index_no}.png
    filename = f"team{team}_subject{subject}_no{index_no}.png"
    output_path = IMAGES_DIR / filename
    
    # API가 설정되어 있으면 API 사용, 아니면 더미
    if IMAGE_API_URL and IMAGE_API_KEY:
        success = generate_image_api(prompt, output_path)
        if not success:
            # API 실패 시 더미로 폴백
            success = generate_image_dummy(prompt, output_path)
    else:
        success = generate_image_dummy(prompt, output_path)
    
    if success:
        return output_path
    return None
