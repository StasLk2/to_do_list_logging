from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from logging_config import db_logger

SQLALCHEMY_DATABASE_URL = "sqlite:///./todo.db"

try:
    engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base = declarative_base()
except Exception as e:
    db_logger.error(f"Database connection error: {e}", exc_info=True)
    raise

def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        db_logger.error(f"Database session error: {e}", exc_info=True)
        raise
    finally:
        db.close()