from datetime import datetime, timedelta, timezone
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models import Task, AuditEvent

def build_dashboard_report(db: Session) -> dict:
    total = db.query(func.count(Task.id)).scalar() or 0
    completed = db.query(func.count(Task.id)).filter(Task.status == "Выполнена").scalar() or 0
    active = total - completed
    high_priority = db.query(func.count(Task.id)).filter(Task.priority == "Высокий").scalar() or 0
    events_total = db.query(func.count(AuditEvent.id)).scalar() or 0
    since = datetime.now(timezone.utc) - timedelta(days=7)
    recent_events = db.query(func.count(AuditEvent.id)).filter(AuditEvent.created_at >= since).scalar() or 0
    completion_rate = round((completed / total) * 100) if total else 0
    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "active_tasks": active,
        "high_priority_tasks": high_priority,
        "total_events": events_total,
        "events_last_7_days": recent_events,
        "completion_rate": completion_rate,
    }

def get_recent_events(db: Session, limit: int = 20):
    return db.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit).all()
