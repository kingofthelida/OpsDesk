from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Task
from app.services.audit import record_event
from app.services.reporting import build_dashboard_report

def make_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()

def test_report_counts_tasks_and_events():
    db = make_db()
    db.add_all([
        Task(title="Первая", priority="Высокий", status="Новая"),
        Task(title="Вторая", priority="Обычный", status="Выполнена"),
    ])
    db.commit()
    record_event(db, "task.created", "Создана задача")
    report = build_dashboard_report(db)
    assert report["total_tasks"] == 2
    assert report["completed_tasks"] == 1
    assert report["active_tasks"] == 1
    assert report["high_priority_tasks"] == 1
    assert report["total_events"] == 1
    assert report["completion_rate"] == 50
    db.close()

def test_empty_report_is_safe():
    db = make_db()
    report = build_dashboard_report(db)
    assert report["total_tasks"] == 0
    assert report["completion_rate"] == 0
    db.close()
