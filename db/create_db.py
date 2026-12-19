import os
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, text
from db.connection import DATABASE_URL, POSTGRES_URL, DB_NAME

SCHEMA = """
CREATE TABLE IF NOT EXISTS components (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100)  NOT NULL,
    category    VARCHAR(50)   NOT NULL,
    price       NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    quantity    INTEGER       NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    description TEXT
);
"""

SEED_FILE = Path(__file__).with_name("insert data.sql")

if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", DB_NAME):
    raise ValueError(f"Invalid database name: {DB_NAME}")


def create_database():
    engine = create_engine(POSTGRES_URL, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        exists = conn.execute(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": DB_NAME}).fetchone()
        if exists:
            print(f"- Database '{DB_NAME}' already exists, skipping.")
        else:
            conn.execute(text(f'CREATE DATABASE "{DB_NAME}"'))
            print(f"- Database '{DB_NAME}' created.")
    engine.dispose()


def create_tables():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        components_exists = conn.execute(
            text("SELECT to_regclass('public.components') IS NOT NULL")
        ).scalar_one()
        conn.execute(text(SCHEMA))
        if not components_exists:
            conn.exec_driver_sql(SEED_FILE.read_text(encoding="utf-8"))
            print("- Sample inventory data loaded.")
        conn.commit()
        tables = conn.execute(text(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        )).fetchall()
        print(f"- Tables in '{DB_NAME}': {[t[0] for t in tables]}")
    engine.dispose()


if __name__ == "__main__":
    try:
        if os.getenv("SKIP_CREATE_DB") == "1":
            print("- SKIP_CREATE_DB=1, skipping database creation.")
        else:
            create_database()
        create_tables()
        print("Database setup complete.")
    except Exception as e:
        print(f"Setup failed: {e}")
        sys.exit(1)
