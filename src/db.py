from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session
from typing import Generator
import os
from dotenv import load_dotenv
from urllib.parse import quote_plus
load_dotenv()

def get_database_url()->str:  
    DB_DWH_HOST=os.getenv("DB_DWH_HOST")
    DB_DWH_PORT=os.getenv("DB_DWH_PORT")
    DB_DWH_USER=os.getenv("DB_DWH_USER")
    DB_DWH_PASSWORD=os.getenv("DB_DWH_PASSWORD")
    DB_DWH_DB=os.getenv("DB_DWH_DB")

    if not all([DB_DWH_HOST, DB_DWH_PORT, DB_DWH_USER, DB_DWH_PASSWORD, DB_DWH_DB]):
        raise ValueError(
            "Database Config variable is not set. Please check your .env file."
        )
    
    encoded_password = quote_plus(DB_DWH_PASSWORD) if DB_DWH_PASSWORD else ""
    return f"postgresql://{DB_DWH_USER}:{encoded_password}@{DB_DWH_HOST}:{DB_DWH_PORT}/{DB_DWH_DB}"    

engine = create_engine(
    get_database_url(),
    echo=False,
    pool_pre_ping=True,
    pool_size=5,        # NEW: Default pool size
    max_overflow=10,    # NEW: Maximum extra connections
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
