from typing import Annotated, Literal
from fastapi import APIRouter, Request, Depends, BackgroundTasks
from src.workspace.auth import access, User
from pydantic import BaseModel, ConfigDict, Field, model_validator
from src.core.audit import Event, EventKind
from src.core.analysis import analyze
from src.core.semantic import enabled, MODEL
from src.core.samples import sample_events
from src.core.gateway import preflight
from src.core.explain import explain
from src.core.policy import POLICY, public_policy

router = APIRouter(prefix="/api/v1")

class EventInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sequence: Annotated[int, Field(strict=True, ge=1)]
    kind: EventKind
    action_id: Annotated[str, Field(min_length=1, max_length=100, pattern=r"^\S+$")] | None = None
    speaker: Literal["agent", "customer"] | None = None
    text: Annotated[str, Field(min_length=1, max_length=4000)] | None = None

    @model_validator(mode="after")
    def check_utterance(self):
        if self.kind == EventKind.UTTERANCE:
            if self.speaker is None or self.text is None or not self.text.strip() or self.action_id is not None:
                raise ValueError("Utterance requires speaker and nonblank text only")
        elif self.text is not None or self.speaker is not None:
            raise ValueError("Text and speaker are only valid for utterances")
        return self

class AuditInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    events: Annotated[list[EventInput], Field(min_length=1, max_length=1000)]
    semantic: Annotated[bool, Field(strict=True)] = False

class GatewayInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    history: Annotated[list[EventInput], Field(min_length=1, max_length=999)]
    action_id: Annotated[str, Field(min_length=1, max_length=100, pattern=r"^\S+$")]


def events_from(items: list[EventInput]) -> list[Event]:
    return [Event(e.sequence, e.kind, e.action_id, e.speaker, e.text) for e in items]


def result(events: list[Event], semantic: bool = False) -> dict:
    return analyze(events, semantic)

@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "VoiceSentinel AI", "phase": 9}

@router.get("/demo/{scenario}")
def demo(scenario: Literal["safe", "unsafe"], user: User | None = Depends(access)) -> dict:
    return result(sample_events(scenario == "safe"))

@router.post("/audit")
def audit_call(payload: AuditInput, request: Request, background: BackgroundTasks, user: User | None = Depends(access)) -> dict:
    events = events_from(payload.events)
    outcome = result(events, payload.semantic)
    if user is not None:
        outcome["record"] = request.app.state.store.record(user.username, events, outcome)
        background.add_task(request.app.state.telegram.notify,outcome["record"],outcome)
    request.app.state.metrics.audit(outcome["status"])
    return outcome

@router.get("/policies")
def policies(user: User | None = Depends(access)) -> dict:
    return public_policy()

@router.post("/gateway/check")
def gateway(payload: GatewayInput, user: User | None = Depends(access)) -> dict:
    findings = preflight(events_from(payload.history), payload.action_id)
    return {"decision": "DENY" if findings else "ALLOW", "findings": [explain(f) for f in findings], "policy_version": POLICY.version, "scope": "synthetic-preflight-only", "action_executed": False}

@router.get("/semantic/status")
def semantic_status(user: User | None = Depends(access)) -> dict:
    return {"enabled": enabled(), "model": MODEL, "scope": "advisory-only", "connection_verified": False}
