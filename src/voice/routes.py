from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Request, BackgroundTasks
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from src.workspace.auth import User, access
from src.core.semantic import enabled, MODEL
from .service import evaluate

router = APIRouter(prefix='/api/v1/voice')
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]

class Turn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    customer: Text
    language: Literal['en','hi','te'] = 'en'
    use_model: Annotated[bool, Field(strict=True)] = False
    candidate: Text | None = None

@router.get('/status')
def status(user: User | None = Depends(access)):
    return {'model_enabled':enabled(), 'model':MODEL, 'mode':'bounded-turn-demo', 'languages':['en','hi','te']}

@router.post('/turn')
def turn(payload: Turn, request: Request, background: BackgroundTasks, user: User | None = Depends(access)):
    events, outcome, decision = evaluate(payload.customer,payload.language,payload.use_model,payload.candidate)
    if user is not None:
        outcome['record'] = request.app.state.store.record(user.username,events,outcome)
        background.add_task(request.app.state.telegram.notify,outcome["record"],outcome)
    request.app.state.metrics.audit(outcome["status"])
    return {**decision, 'audit':outcome}
