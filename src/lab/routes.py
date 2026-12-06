from threading import Lock
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from src.workspace.auth import access, User
from .benchmark import run

router=APIRouter(prefix='/api/v1/lab', tags=['Synthetic lab'])
_lock=Lock()

class Experiment(BaseModel):
    model_config=ConfigDict(extra='forbid')
    calls: Annotated[int,Field(strict=True,ge=1,le=5000)]=1000
    seed: Annotated[int,Field(strict=True,ge=0,le=2**32-1)]=2027
    profile: Literal['mixed','adversarial','structural']='mixed'
    split: Literal['baseline','challenge','validation']='challenge'

@router.post('/run')
def experiment(payload:Experiment, user:User|None=Depends(access)):
    if not _lock.acquire(blocking=False): raise HTTPException(429,'A laboratory experiment is already running')
    try:
        return run(payload.calls,payload.seed,payload.profile,payload.split,1)
    finally:
        _lock.release()
