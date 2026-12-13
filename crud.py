from sqlalchemy.orm import Session
from models import User, Task
from schemas import UserCreate, TaskCreate
from logging_config import db_logger
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_user_by_username(db: Session, username: str):
    try:
        return db.query(User).filter(User.username == username).first()
    except Exception as e:
        db_logger.error(f"DB error in get_user_by_username: {e}", exc_info=True)
        raise

def create_user(db: Session, user: UserCreate):
    try:
        hashed = hash_password(user.password)
        db_user = User(username=user.username, hashed_password=hashed)
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    except Exception as e:
        db_logger.error(f"DB error in create_user: {e}", exc_info=True)
        db.rollback()
        raise

def authenticate_user(db: Session, username: str, password: str):
    user = get_user_by_username(db, username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user

def get_user_tasks(db: Session, user_id: int, skip: int = 0, limit: int = 100):
    try:
        return db.query(Task).filter(Task.user_id == user_id).offset(skip).limit(limit).all()
    except Exception as e:
        db_logger.error(f"DB error in get_user_tasks: {e}", exc_info=True)
        raise

def create_task(db: Session, task: TaskCreate, user_id: int):
    try:
        db_task = Task(**task.dict(), user_id=user_id)
        db.add(db_task)
        db.commit()
        db.refresh(db_task)
        return db_task
    except Exception as e:
        db_logger.error(f"DB error in create_task: {e}", exc_info=True)
        db.rollback()
        raise

def update_task_status(db: Session, task_id: int, completed: bool):
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if task:
            task.completed = completed
            db.commit()
            db.refresh(task)
        return task
    except Exception as e:
        db_logger.error(f"DB error in update_task_status: {e}", exc_info=True)
        db.rollback()
        raise

def delete_task(db: Session, task_id: int):
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if task:
            db.delete(task)
            db.commit()
        return task
    except Exception as e:
        db_logger.error(f"DB error in delete_task: {e}", exc_info=True)
        db.rollback()
        raise