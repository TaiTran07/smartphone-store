from pathlib import Path
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, MetaData, select, text

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
SQLITE_PATH = BASE_DIR / "app.db"
SQLITE_URL = f"sqlite:///{SQLITE_PATH.resolve().as_posix()}"

MYSQL_URL = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_OLD")
if not MYSQL_URL or not MYSQL_URL.startswith("mysql"):
    raise SystemExit("Khong tim thay DATABASE_URL MySQL trong .env")

if SQLITE_PATH.exists():
    SQLITE_PATH.unlink()

print("MySQL source:", MYSQL_URL)
print("SQLite target:", SQLITE_URL)

# 1) Doc du lieu nguon tu MySQL
source_engine = create_engine(MYSQL_URL)
source_meta = MetaData()
print("\n[1] Dang doc schema MySQL...")
source_meta.reflect(bind=source_engine)
print("[2] So bang MySQL:", len(source_meta.tables))
print("    ", ", ".join(source_meta.tables.keys()))

# 2) Bat app sang SQLite de tao schema bang chinh model Flask
os.environ["DATABASE_URL"] = SQLITE_URL

from app import create_app
from app.extensions import db

app = create_app()

with app.app_context():
    print("\n[3] Tao schema SQLite bang model Flask...")
    db.drop_all()
    db.create_all()

    target_engine = db.engine

    with source_engine.connect() as source_conn, target_engine.begin() as target_conn:
        target_conn.execute(text("PRAGMA foreign_keys=OFF"))

        total_rows = 0

        for table in db.metadata.sorted_tables:
            table_name = table.name

            if table_name not in source_meta.tables:
                print(f"Bo qua {table_name}: khong co trong MySQL")
                continue

            print(f"\nDang copy bang: {table_name}")
            rows = source_conn.execute(select(source_meta.tables[table_name])).mappings().all()
            print(f"So dong: {len(rows)}")

            if rows:
                target_conn.execute(table.insert(), [dict(r) for r in rows])
                total_rows += len(rows)

    print("\n[4] Kiem tra nhanh SQLite...")
    with target_engine.connect() as conn:
        table_names = [row[0] for row in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"))]
        print("Bang trong SQLite:", table_names)

        if "banners" in table_names:
            banner_count = conn.execute(text("SELECT COUNT(*) FROM banners")).scalar()
            print("So dong banners:", banner_count)
        else:
            print("KHONG CO bang banners")

    print("\n==============================")
    print("Da copy du lieu tu MySQL sang SQLite thanh cong")
    print("File SQLite:", SQLITE_PATH)
    print("Tong so dong da copy:", total_rows)
    print("==============================")