from fastapi import FastAPI, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from datetime import date
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.middleware.sessions import SessionMiddleware
import secrets

from database import engine, Base, get_db
from models import User as UserModel, Task as TaskModel
from schemas import UserCreate, TaskCreate
import crud
from auth import create_session, get_user_id_from_session, delete_session, get_current_user_id
from logging_config import api_logger

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=secrets.token_urlsafe(32))

jinja_env = Environment(
    loader=FileSystemLoader("templates"),
    autoescape=select_autoescape(["html", "xml"]),
    auto_reload=True,
    cache_size=0
)

class NoCacheTemplates:
    def __init__(self, env):
        self.env = env
    def TemplateResponse(self, name: str, context: dict, status_code: int = 200):
        template = self.env.get_template(name)
        content = template.render(context)
        return HTMLResponse(content=content, status_code=status_code)

templates = NoCacheTemplates(jinja_env)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.exception_handler(404)
async def not_found_handler(request: Request, exc: Exception):
    api_logger.error(f"Wrong URL endpoint: {request.method} {request.url.path} - 404 Not Found")
    return templates.TemplateResponse("404.html", {"request": request}, status_code=404)

@app.middleware("http")
async def log_404_middleware(request: Request, call_next):
    response = await call_next(request)
    if response.status_code == 404:
        api_logger.error(f"Wrong URL endpoint (middleware): {request.method} {request.url.path}")
    return response

def get_authenticated(request: Request) -> bool:
    token = request.session.get("session_token")
    return token is not None and get_user_id_from_session(token) is not None

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    authenticated = get_authenticated(request)
    return templates.TemplateResponse("home.html", {"request": request, "authenticated": authenticated})

@app.get("/register", response_class=HTMLResponse)
async def register_form(request: Request):
    authenticated = get_authenticated(request)
    return templates.TemplateResponse("register.html", {"request": request, "authenticated": authenticated})

@app.post("/register")
async def register(username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    existing = crud.get_user_by_username(db, username)
    if existing:
        raise HTTPException(status_code=400, detail="Имя пользователя уже существует")
    user_create = UserCreate(username=username, password=password)
    crud.create_user(db, user_create)
    return RedirectResponse(url="/login", status_code=303)

@app.get("/login", response_class=HTMLResponse)
async def login_form(request: Request):
    authenticated = get_authenticated(request)
    return templates.TemplateResponse("login.html", {"request": request, "authenticated": authenticated})

@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = crud.authenticate_user(db, username, password)
    if not user:
        raise HTTPException(status_code=401, detail="Неверное имя пользователя или пароль")
    token = create_session(user.id)
    request.session["session_token"] = token
    return RedirectResponse(url="/tasks", status_code=303)

@app.get("/logout")
async def logout(request: Request):
    token = request.session.get("session_token")
    if token:
        delete_session(token)
        request.session.pop("session_token", None)
    return RedirectResponse(url="/", status_code=303)

@app.get("/tasks", response_class=HTMLResponse)
async def get_tasks(request: Request, db: Session = Depends(get_db)):
    user_id = get_current_user_id(request)
    user = db.query(UserModel).filter(UserModel.id == user_id).first()
    tasks = crud.get_user_tasks(db, user_id)
    authenticated = True
    return templates.TemplateResponse("tasks.html", {"request": request, "user": user, "tasks": tasks, "authenticated": authenticated})

@app.post("/tasks", response_class=RedirectResponse)
async def create_task(
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    due_date: str = Form(...),
    db: Session = Depends(get_db)
):
    user_id = get_current_user_id(request)
    try:
        due_date_obj = date.fromisoformat(due_date)
    except ValueError as e:
        api_logger.error(f"Incorrect date format: {due_date} - {e}", exc_info=True)
        raise HTTPException(status_code=422, detail="Неверный формат даты")
    if not title or len(title) < 1:
        api_logger.error("Empty title")
        raise HTTPException(status_code=422, detail="Название задачи не может быть пустым")
    task_create = TaskCreate(title=title, description=description, due_date=due_date_obj)
    crud.create_task(db, task_create, user_id)
    return RedirectResponse(url="/tasks", status_code=303)

@app.post("/tasks/{task_id}/toggle", response_class=RedirectResponse)
async def toggle_task(request: Request, task_id: int, db: Session = Depends(get_db)):
    user_id = get_current_user_id(request)
    task = db.query(TaskModel).filter(TaskModel.id == task_id, TaskModel.user_id == user_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    crud.update_task_status(db, task_id, not task.completed)
    return RedirectResponse(url="/tasks", status_code=303)

@app.post("/tasks/{task_id}/delete", response_class=RedirectResponse)
async def delete_task(request: Request, task_id: int, db: Session = Depends(get_db)):
    user_id = get_current_user_id(request)
    task = db.query(TaskModel).filter(TaskModel.id == task_id, TaskModel.user_id == user_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    crud.delete_task(db, task_id)
    return RedirectResponse(url="/tasks", status_code=303)