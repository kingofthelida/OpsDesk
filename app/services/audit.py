from sqlalchemy.orm import Session
from app.models import AuditEvent

def record_event(
    db: Session,
    action: str,
    message: str,
    entity_type: str = "system",
    entity_id: int | None = None,
) -> AuditEvent:
    event = AuditEvent(
        action=action,
        message=message,
        entity_type=entity_type,
        entity_id=entity_id,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event
