from fastapi import Request, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from crud import get_user_by_username
import secrets

SESSION_STORE = {}

def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    SESSION_STORE[token] = user_id
    return token

def get_user_id_from_session(token: str) -> int | None:
    return SESSION_STORE.get(token)

def delete_session(token: str):
    if token in SESSION_STORE:
        del SESSION_STORE[token]

def get_current_user_id(request: Request) -> int:
    token = request.session.get("session_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    user_id = get_user_id_from_session(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid session")
    return user_id