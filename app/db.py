"""
SQLite 데이터베이스 연결 및 CRUD 작업
"""
import sqlite3
from pathlib import Path
from typing import Optional
from datetime import datetime
from app.config import DB_PATH, TEAMS, SUBJECTS, SLOTS


def get_db_connection():
    """데이터베이스 연결 생성"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """데이터베이스 초기화 (테이블 생성)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 제출 데이터 테이블 (team, subject, slot별 최신값만 유지)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team INTEGER NOT NULL,
            subject TEXT NOT NULL,
            slot TEXT NOT NULL,
            text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(team, subject, slot)
        )
    """)
    
    # 생성된 이미지 테이블
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team INTEGER NOT NULL,
            subject TEXT NOT NULL,
            index_no INTEGER NOT NULL,
            image_path TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            slack_sent BOOLEAN DEFAULT 0,
            UNIQUE(team, subject, index_no)
        )
    """)
    
    conn.commit()
    conn.close()


def upsert_submission(team: int, subject: str, slot: str, text: str) -> bool:
    """
    제출 데이터 저장/업데이트 (최신값으로 overwrite)
    """
    if slot not in SLOTS:
        return False
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO submissions (team, subject, slot, text)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(team, subject, slot) DO UPDATE SET
                text = excluded.text,
                created_at = CURRENT_TIMESTAMP
        """, (team, subject, slot, text))
        
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"Error upserting submission: {e}")
        return False
    finally:
        conn.close()


def get_submissions(team: int, subject: Optional[str] = None) -> list[dict]:
    """
    제출 데이터 조회
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if subject:
        cursor.execute("""
            SELECT slot, text, created_at
            FROM submissions
            WHERE team = ? AND subject = ?
            ORDER BY slot
        """, (team, subject))
    else:
        cursor.execute("""
            SELECT subject, slot, text, created_at
            FROM submissions
            WHERE team = ?
            ORDER BY subject, slot
        """, (team,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]


def get_subject_status(team: int, subject: str) -> dict:
    """
    특정 대상자의 슬롯 채움 상태 반환
    """
    submissions = get_submissions(team, subject)
    slots_dict = {slot: None for slot in SLOTS}
    
    for sub in submissions:
        slots_dict[sub["slot"]] = sub["text"]
    
    is_complete = all(slots_dict.values())
    
    return {
        "team": team,
        "subject": subject,
        "slots": slots_dict,
        "is_complete": is_complete
    }


def get_team_status(team: int) -> list[dict]:
    """
    팀 전체 상태 반환
    """
    status_list = []
    for subject in SUBJECTS:
        status_list.append(get_subject_status(team, subject))
    return status_list


def save_image(team: int, subject: str, index_no: int, image_path: str) -> Optional[int]:
    """
    생성된 이미지 정보 저장
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO images (team, subject, index_no, image_path)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(team, subject, index_no) DO UPDATE SET
                image_path = excluded.image_path,
                created_at = CURRENT_TIMESTAMP
        """, (team, subject, index_no, image_path))

        # NOTE:
        # SQLite에서 ON CONFLICT DO UPDATE가 실행되면 lastrowid가 0/이전값으로 남을 수 있어
        # "이미지 저장 실패"로 오판할 수 있습니다. 항상 실제 row id를 조회해서 반환합니다.
        conn.commit()
        cursor.execute(
            "SELECT id FROM images WHERE team = ? AND subject = ? AND index_no = ?",
            (team, subject, index_no),
        )
        row = cursor.fetchone()
        return int(row["id"]) if row and row["id"] is not None else None
    except Exception as e:
        conn.rollback()
        print(f"Error saving image: {e}")
        return None
    finally:
        conn.close()


def mark_slack_sent(image_id: int):
    """
    Slack 전송 완료 표시
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            UPDATE images SET slack_sent = 1 WHERE id = ?
        """, (image_id,))
        conn.commit()
    except Exception as e:
        print(f"Error marking slack sent: {e}")
    finally:
        conn.close()


def get_gallery(team: int) -> list[dict]:
    """
    팀 갤러리 조회
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, team, subject, index_no, image_path, created_at, slack_sent
        FROM images
        WHERE team = ?
        ORDER BY created_at DESC
    """, (team,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]
