import os
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT") or "5432"
DB_NAME = os.getenv("DB_NAME")

missing = [name for name, value in {
    "DB_USER": DB_USER,
    "DB_PASS": DB_PASS,
    "DB_HOST": DB_HOST,
    "DB_NAME": DB_NAME,
}.items() if not value]
if missing:
    raise RuntimeError(f"Missing required database environment variables: {', '.join(missing)}")

credentials = f"{quote_plus(DB_USER)}:{quote_plus(DB_PASS)}"
DB_SSLMODE = os.getenv("DB_SSLMODE", "prefer")
DATABASE_URL = f"postgresql+psycopg2://{credentials}@{DB_HOST}:{DB_PORT}/{DB_NAME}?sslmode={DB_SSLMODE}"
POSTGRES_URL = f"postgresql+psycopg2://{credentials}@{DB_HOST}:{DB_PORT}/postgres"  # for CREATE DATABASE

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=1800, pool_size=5, max_overflow=10)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    """FastAPI dependency: gives each request its own DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()