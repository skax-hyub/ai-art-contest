"""
Streamlit 사용자 입력 UI
모바일 반응형 고려: 입력 UI 단순, 버튼/입력칸 크게
"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import streamlit as st
import requests
from app.config import TEAMS, SUBJECTS, SLOTS, ADMIN_CODE
from app.prompt_guard import get_slot_display_name
from app.utils import generate_qr_code, get_local_url

# 페이지 설정 (모바일 최적화)
st.set_page_config(
    page_title="팀빌딩 게임",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# API 서버 URL (환경에 따라 변경)
try:
    API_BASE_URL = st.secrets.get("API_BASE_URL", "http://localhost:8000")
except:
    import os
    API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# 세션 상태 초기화
if "admin_mode" not in st.session_state:
    st.session_state.admin_mode = False


def submit_description(team: int, subject: str, slot: str, text: str) -> dict:
    """API로 제출"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/submit",
            json={
                "team": team,
                "subject": subject,
                "slot": slot,
                "text": text
            },
            timeout=5
        )
        if response.status_code == 200:
            return {"success": True, "message": "제출되었습니다! 🎉"}
        else:
            return {"success": False, "message": f"오류: {response.json().get('detail', '알 수 없는 오류')}"}
    except Exception as e:
        return {"success": False, "message": f"연결 오류: {str(e)}"}


def get_team_status(team: int) -> dict:
    """팀 상태 조회"""
    try:
        response = requests.get(f"{API_BASE_URL}/status", params={"team": team}, timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except:
        return None


def generate_portrait(team: int, subject: str, index_no: int) -> dict:
    """이미지 생성 요청"""
    try:
        response = requests.post(
            f"{API_BASE_URL}/generate",
            json={
                "team": team,
                "subject": subject,
                "index_no": index_no
            },
            timeout=60
        )
        if response.status_code == 200:
            return {"success": True, "data": response.json()}
        else:
            return {"success": False, "message": response.json().get("detail", "생성 실패")}
    except Exception as e:
        return {"success": False, "message": str(e)}


# 사이드바: 관리자 모드
with st.sidebar:
    st.title("🔐 관리자")
    admin_code_input = st.text_input("관리자 코드", type="password")
    if st.button("관리자 모드 진입"):
        if admin_code_input == ADMIN_CODE:
            st.session_state.admin_mode = True
            st.success("관리자 모드 활성화")
        else:
            st.error("잘못된 코드")
    
    if st.session_state.admin_mode:
        if st.button("일반 모드로 돌아가기"):
            st.session_state.admin_mode = False
            st.rerun()


# 메인 화면
if st.session_state.admin_mode:
    # 관리자 화면
    st.title("🎨 관리자 화면")
    
    selected_team = st.selectbox("팀 선택", TEAMS, key="admin_team")
    
    # 상태 조회
    if st.button("상태 조회"):
        status_data = get_team_status(selected_team)
        if status_data:
            st.subheader(f"{selected_team}조 상태")
            for subject_data in status_data["subjects"]:
                with st.expander(f"대상자 {subject_data['subject']}"):
                    for slot, text in subject_data["slots"].items():
                        st.write(f"**{get_slot_display_name(slot)}**: {text if text else '(비어있음)'}")
                    if subject_data["is_complete"]:
                        st.success("✅ 모든 슬롯 완료")
                    else:
                        missing = [s for s, t in subject_data["slots"].items() if not t]
                        st.warning(f"⚠️ 누락: {', '.join(missing)}")
    
    st.divider()
    
    # 이미지 생성
    st.subheader("이미지 생성")
    gen_subject = st.selectbox("대상자", SUBJECTS, key="gen_subject")
    gen_index = st.number_input("초상화 번호", min_value=1, max_value=6, value=1, key="gen_index")
    
    if st.button("생성하기", type="primary", use_container_width=True):
        with st.spinner("이미지 생성 중..."):
            result = generate_portrait(selected_team, gen_subject, gen_index)
            if result["success"]:
                st.success("생성 완료!")
                st.json(result["data"])
                
                # 이미지 표시
                image_path = result["data"].get("image_path")
                if image_path and Path(image_path).exists():
                    st.image(image_path, caption=f"{selected_team}조 - 초상화 #{gen_index}")
                    st.write(f"**프롬프트**: {result['data'].get('prompt', '')}")
                    st.write(f"**Slack 전송**: {'✅ 완료' if result['data'].get('slack_sent') else '❌ 실패'}")
            else:
                st.error(f"생성 실패: {result['message']}")

else:
    # 일반 사용자 화면
    st.title("🎨 팀빌딩 게임")
    st.markdown("### 조원 초상화 묘사하기")
    
    # 안내 문구
    st.info("""
    📱 **사용 방법**
    1. 아래 폼을 작성하여 제출하세요
    2. 각 슬롯은 한 번만 작성 가능합니다 (최신값으로 업데이트)
    3. 부적절한 표현은 자동으로 순화됩니다
    """)
    
    st.warning("""
    ⚠️ **주의사항**
    - 비하, 비교, 체형, 나이, 조롱 표현은 자동으로 제거/순화됩니다
    - 따뜻하고 존중하는 톤으로 작성해주세요
    """)
    
    # 입력 폼
    col1, col2 = st.columns(2)
    
    with col1:
        team = st.selectbox(
            "팀 선택",
            TEAMS,
            key="user_team",
            help="자신이 속한 팀을 선택하세요"
        )
        
        subject = st.selectbox(
            "대상자 선택",
            SUBJECTS,
            key="user_subject",
            help="묘사할 조원을 선택하세요 (A~F)"
        )
    
    with col2:
        slot = st.selectbox(
            "슬롯 선택",
            SLOTS,
            format_func=get_slot_display_name,
            key="user_slot",
            help="담당할 묘사 항목을 선택하세요"
        )
    
    text = st.text_area(
        "묘사 입력",
        placeholder="예: 긴 갈색 머리, 큰 눈, 밝은 미소...",
        height=150,
        key="user_text",
        help="대상자의 특징을 자유롭게 묘사하세요"
    )
    
    # 제출 버튼 (크게)
    if st.button("제출하기", type="primary", use_container_width=True):
        if not text.strip():
            st.error("묘사를 입력해주세요")
        else:
            result = submit_description(team, subject, slot, text)
            if result["success"]:
                st.success(result["message"])
                st.balloons()
            else:
                st.error(result["message"])
    
    st.divider()
    
    # QR 코드 표시 (로컬 실행 시)
    if "localhost" in API_BASE_URL or "127.0.0.1" in API_BASE_URL:
        st.subheader("📱 QR 코드")
        current_url = get_local_url()
        qr_image = generate_qr_code(current_url)
        st.image(qr_image, caption="이 URL을 QR로 배포하세요")
        st.code(current_url)
