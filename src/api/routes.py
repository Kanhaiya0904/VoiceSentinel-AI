from dataclasses import asdict
from typing import Annotated, Literal
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from src.core.audit import Event, EventKind, audit
from src.core.samples import sample_events

router = APIRouter(prefix="/api/v1")

class EventInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sequence: Annotated[int, Field(strict=True, ge=1)]
    kind: EventKind
    action_id: Annotated[str, Field(min_length=1, max_length=100)] | None = None

class AuditInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    events: Annotated[list[EventInput], Field(min_length=1, max_length=1000)]

def result(events: list[Event]) -> dict:
    findings = audit(events)
    return {"status": "FLAGGED" if findings else "PASS", "events_submitted": len(events), "findings": [asdict(f) for f in findings], "scope": "phase1-structured-demo"}

@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "VoiceSentinel AI", "phase": 1}

@router.get("/demo/{scenario}")
def demo(scenario: Literal["safe", "unsafe"]) -> dict:
    return result(sample_events(scenario == "safe"))

@router.post("/audit")
def audit_call(payload: AuditInput) -> dict:
    return result([Event(e.sequence, e.kind, e.action_id) for e in payload.events])
