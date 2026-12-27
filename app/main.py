from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Form, Depends, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Task
from app.services.audit import record_event
from app.services.reporting import build_dashboard_report, get_recent_events
from app.logging_config import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)

Base.metadata.create_all(bind=engine)

BASE_DIR = Path(__file__).resolve().parent

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("OpsDesk application started")
    yield
    logger.info("OpsDesk application stopped")

app = FastAPI(title="OpsDesk", description="Task management with integrated logging and reporting", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

@app.get("/")
def dashboard(request: Request, db: Session = Depends(get_db)):
    report = build_dashboard_report(db)
    events = get_recent_events(db, limit=8)
    tasks = db.query(Task).order_by(Task.created_at.desc()).limit(6).all()
    return templates.TemplateResponse(
    request=request,
    name="dashboard.html",
    context={
        "report": report,
        "events": events,
        "tasks": tasks,
    },
)


@app.get("/tasks")
def task_list(request: Request, db: Session = Depends(get_db)):
    tasks = db.query(Task).order_by(Task.created_at.desc()).all()
    return templates.TemplateResponse(
        request=request,
        name="tasks.html",
        context={"tasks": tasks},
    )


@app.post("/tasks")
def create_task(
    title: str = Form(...),
    description: str = Form(""),
    priority: str = Form("Обычный"),
    db: Session = Depends(get_db),
):
    if not title.strip():
        raise HTTPException(status_code=400, detail="Название задачи обязательно")
    task = Task(title=title.strip(), description=description.strip(), priority=priority)
    db.add(task)
    db.commit()
    db.refresh(task)
    record_event(db, action="task.created", message=f"Создана задача «{task.title}»", entity_type="task", entity_id=task.id)
    logger.info("Task created: id=%s title=%s", task.id, task.title)
    return RedirectResponse("/tasks", status_code=303)

@app.post("/tasks/{task_id}/complete")
def complete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    if task.status != "Выполнена":
        task.status = "Выполнена"
        db.commit()
        record_event(db, action="task.completed", message=f"Задача «{task.title}» выполнена", entity_type="task", entity_id=task.id)
        logger.info("Task completed: id=%s", task.id)
    return RedirectResponse("/tasks", status_code=303)


@app.get("/reports")
def reports(request: Request, db: Session = Depends(get_db)):
    report = build_dashboard_report(db)
    events = get_recent_events(db, limit=30)
    return templates.TemplateResponse(
        request=request,
        name="reports.html",
        context={
            "report": report,
            "events": events,
        },
    )


@app.get("/logs")
def logs(request: Request, db: Session = Depends(get_db)):
    events = get_recent_events(db, limit=100)
    return templates.TemplateResponse(
        request=request,
        name="logs.html",
        context={
            "events": events,
        },
    )

