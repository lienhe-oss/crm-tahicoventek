"""Kết nối cơ sở dữ liệu (SQLAlchemy). Mỗi lần gọi API mở 1 phiên, xong thì đóng."""
from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from . import config


class Base(DeclarativeBase):
    pass


def _tao_engine(url: str):
    if url.startswith("sqlite"):
        eng = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(eng, "connect")
        def _bat_khoa_ngoai(conn, _):
            # SQLite mặc định tắt khoá ngoại + ghi chậm khi nhiều người -> bật WAL.
            cur = conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA journal_mode=WAL")
            cur.close()

        return eng
    return create_engine(url, pool_pre_ping=True, pool_size=10, max_overflow=10)


engine = _tao_engine(config.DB_URL)
PhienDB = sessionmaker(bind=engine, expire_on_commit=False)


def dat_lai(url: str):
    """Dùng cho test: trỏ sang cơ sở dữ liệu khác (thư mục tạm)."""
    global engine
    engine = _tao_engine(url)
    PhienDB.configure(bind=engine)


def tao_bang():
    from . import models  # noqa: F401  (nạp model để Base biết các bảng)
    Base.metadata.create_all(engine)


@contextmanager
def phien():
    s = PhienDB()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()
