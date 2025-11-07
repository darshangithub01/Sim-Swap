import os
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from dotenv import load_dotenv

# Load environment variables from a .env file
load_dotenv()

# PgBouncer connection
PGBOUNCER_USER = os.getenv("PGBOUNCER_USER")
PGBOUNCER_PASSWORD = os.getenv("PGBOUNCER_PASSWORD")
POSTGRES_DB = os.getenv("POSTGRES_DB")
PGBOUNCER_HOST = os.getenv("PGBOUNCER_HOST")
PGBOUNCER_PORT = os.getenv("PGBOUNCER_PORT", 5432)

DATABASE_URL = f"postgresql://{PGBOUNCER_USER}:{PGBOUNCER_PASSWORD}@{PGBOUNCER_HOST}:{PGBOUNCER_PORT}/{POSTGRES_DB}"

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True 
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Postgres connection
POSTGRES_USER = os.getenv("POSTGRES_USER")  
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
POSTGRES_HOST = os.getenv("POSTGRES_HOST")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", 5432)

DIRECT_DATABASE_URL = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

ddl_engine = create_engine(
    DIRECT_DATABASE_URL,
    pool_pre_ping=True
)

DDLSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=ddl_engine
)

# Base class for ORM models
Base = declarative_base()

# Dependency for normal queries
def get_db() -> Generator[Session, None, None]:
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dependency for DDL operations
def get_ddl_db() -> Generator[Session, None, None]:
    """
    Use this for partition creation or any DDL operations.
    """
    db: Session = DDLSessionLocal()
    try:
        yield db
    finally:
        db.close()