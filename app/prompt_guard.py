"""
프롬프트 방어 로직 및 최종 프롬프트 합성
부적절한 표현을 필터링하고 순화하여 안전한 프롬프트 생성
"""
import re
from typing import List
from app.config import GHIBLI_STYLE_PROMPT, SLOTS


# 금지 키워드 패턴 (비하, 비교, 체형, 나이, 조롱 등)
FORBIDDEN_PATTERNS = [
    # 비하/욕설
    r"(바보|멍청|병신|미친|개새끼|좆|씨발|개같|지랄)",
    # 체형 관련
    r"(뚱뚱|뚱보|돼지|말라|빼빼|뼈대|뚱땡|비만|과체중|저체중)",
    # 나이 관련
    r"(늙은|늙어|할머니|할아버지|아저씨|아줌마|노인|늙었)",
    # 비교/조롱
    r"(못생|못난|추한|못됐|나쁜|싫은|혐오|역겨)",
    # 성적 표현
    r"(섹시|야한|야시|음란|성적)",
]

# 순화 매핑 (부적절한 표현을 순화된 표현으로 변환)
SANITIZATION_MAP = {
    # 체형 관련 순화
    "뚱뚱": "둥근",
    "말라": "호리호리한",
    "뚱보": "둥근",
    # 나이 관련 순화
    "늙은": "경험이 많은",
    "할머니": "어른",
    "할아버지": "어른",
    # 부정적 표현 순화
    "못생": "독특한",
    "추한": "개성 있는",
    "나쁜": "강한",
}


def sanitize_text(text: str) -> str:
    """
    텍스트에서 부적절한 표현을 제거하거나 순화
    """
    if not text:
        return ""
    
    # 소문자 변환하여 검사
    text_lower = text.lower()
    
    # 금지 패턴 검사 및 제거
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, text_lower):
            # 해당 패턴이 발견되면 해당 부분을 제거
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)
    
    # 순화 매핑 적용
    for bad_word, good_word in SANITIZATION_MAP.items():
        text = re.sub(bad_word, good_word, text, flags=re.IGNORECASE)
    
    # 연속된 공백 정리
    text = re.sub(r"\s+", " ", text).strip()
    
    return text


def build_prompt(team: int, subject: str, slots_data: dict[str, str]) -> str:
    """
    슬롯 데이터를 기반으로 최종 이미지 생성 프롬프트 합성
    
    Args:
        team: 팀 번호
        subject: 대상자 (A-F)
        slots_data: {slot: text} 딕셔너리
    
    Returns:
        최종 프롬프트 문자열
    """
    # 각 슬롯의 텍스트를 순화
    sanitized_slots = {}
    for slot, text in slots_data.items():
        if text:
            sanitized_slots[slot] = sanitize_text(text)
    
    # 슬롯별 설명 생성
    descriptions = []
    
    if sanitized_slots.get("hair"):
        descriptions.append(f"Hair: {sanitized_slots['hair']}")
    
    if sanitized_slots.get("eyes"):
        descriptions.append(f"Eyes: {sanitized_slots['eyes']}")
    
    if sanitized_slots.get("mouth_expression"):
        descriptions.append(f"Expression: {sanitized_slots['mouth_expression']}")
    
    if sanitized_slots.get("overall_vibe"):
        descriptions.append(f"Overall vibe: {sanitized_slots['overall_vibe']}")
    
    if sanitized_slots.get("attitude_feel"):
        descriptions.append(f"Attitude: {sanitized_slots['attitude_feel']}")
    
    # 최종 프롬프트 합성
    character_desc = ", ".join(descriptions) if descriptions else "a friendly character"
    
    final_prompt = f"{character_desc}, {GHIBLI_STYLE_PROMPT}, portrait, high quality, detailed"
    
    return final_prompt


def get_slot_display_name(slot: str) -> str:
    """슬롯 한글 표시명"""
    display_names = {
        "hair": "머리 (길이/스타일/색)",
        "eyes": "눈 (크기 + 인상)",
        "mouth_expression": "입/표정",
        "overall_vibe": "전체 분위기",
        "attitude_feel": "태도/느낌"
    }
    return display_names.get(slot, slot)
