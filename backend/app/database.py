from pathlib import Path
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

ROOT = Path(__file__).resolve().parents[2]
DB_DIR = Path(os.environ.get("BILL_PREDICTION_DATA_DIR", str(ROOT / "database")))
DB_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.environ.get("BILL_PREDICTION_DATABASE_URL", f"sqlite:///{(DB_DIR / 'bill_prediction.db').as_posix()}")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
