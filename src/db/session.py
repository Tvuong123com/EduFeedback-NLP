"""
Module quản lý kết nối cơ sở dữ liệu và phiên làm việc (Database Session) cho EduFeedback AI.
Hỗ trợ SQLite cục bộ và sẵn sàng cho PostgreSQL.
Kích hoạt ràng buộc khóa ngoại (Foreign Keys) cho SQLite.
"""

import os
import sys
from pathlib import Path
from typing import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, declarative_base, Session

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_DB_PATH = DATA_DIR / "edufeedback.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")

# Cấu hình engine
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    echo=False,
    future=True,
)

# Kích hoạt ràng buộc khóa ngoại (Foreign Keys) trong SQLite
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    bind=engine,
    future=True,
)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Dependency generator cho FastAPI endpoints."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Context manager cho các script hoặc tiến trình background."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _ensure_v4_sqlite_columns() -> None:
    """Bổ sung an toàn các cột nghiệp vụ v4.0 trên tệp SQLite hiện hữu mà không làm mất dữ liệu."""
    if not DATABASE_URL.startswith("sqlite"):
        return
    migrations = [
        ("feedbacks", "upvote_count", "ALTER TABLE feedbacks ADD COLUMN upvote_count INTEGER DEFAULT 1"),
        ("feedbacks", "campaign_code", "ALTER TABLE feedbacks ADD COLUMN campaign_code VARCHAR(50)"),
        ("action_tickets", "official_response", "ALTER TABLE action_tickets ADD COLUMN official_response TEXT"),
        ("action_tickets", "student_csat", "ALTER TABLE action_tickets ADD COLUMN student_csat VARCHAR(30)"),
    ]
    try:
        with engine.begin() as conn:
            for table_name, col_name, ddl in migrations:
                rows = conn.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
                existing_cols = {r[1] for r in rows}
                if rows and col_name not in existing_cols:
                    conn.execute(text(ddl))
    except Exception:
        pass


def init_db(drop_all: bool = False) -> None:
    """Khởi tạo toàn bộ các bảng trong cơ sở dữ liệu và đồng bộ schema v4.0."""
    if drop_all:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    _ensure_v4_sqlite_columns()
