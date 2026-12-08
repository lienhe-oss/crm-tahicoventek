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
            # 06/12/2026 Lượt 1F: để SAVEPOINT (thử từng dòng nhập Excel rồi bỏ nếu lỗi / chạy thử không ghi) chạy đúng trên
            # SQLite: tắt cách tự mở giao dịch của thư viện sqlite3, tự gửi BEGIN (cách SQLAlchemy hướng dẫn).
            conn.isolation_level = None

        @event.listens_for(eng, "begin")
        def _bat_dau(conn):
            conn.exec_driver_sql("BEGIN")

        return eng
    # 09/12/2026: PostgreSQL trả giờ theo múi giờ máy (máy chủ = giờ VN) -> lệch cách SQLite (luôn UTC) mà code + test dựa vào
    # (chạy thử trên PostgreSQL: 3 test công việc sai giờ). Ép mọi kết nối dùng UTC; đổi sang giờ VN chỉ ở chỗ hiển thị như cũ.
    return create_engine(url, pool_pre_ping=True, pool_size=10, max_overflow=10, connect_args={"options": "-c timezone=UTC"})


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
    nang_cap()


def nang_cap():
    """CSDL cũ thiếu cột mới (bản sau thêm cột) -> tự thêm cột (chỉ THÊM, không xoá / sửa dữ liệu).

    05/12/2026 Lượt 0. Chỉ thêm cột cho phép trống; cột bắt buộc mới phải viết bước nâng cấp riêng.
    """
    from sqlalchemy import inspect, text
    insp = inspect(engine)
    them = []
    for bang in Base.metadata.sorted_tables:
        if not insp.has_table(bang.name):
            continue
        co = {c["name"] for c in insp.get_columns(bang.name)}
        for cot in bang.columns:
            if cot.name in co:
                continue
            if not cot.nullable:
                raise RuntimeError(f"CSDL cũ thiếu cột bắt buộc {bang.name}.{cot.name} — cần bước nâng cấp riêng.")
            kieu = cot.type.compile(dialect=engine.dialect)
            them.append(f'ALTER TABLE {bang.name} ADD COLUMN {cot.name} {kieu}')
    if them:
        with engine.begin() as c:
            for lenh in them:
                c.execute(text(lenh))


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
