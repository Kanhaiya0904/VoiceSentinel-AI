from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from pydantic import BaseModel, ConfigDict, Field
from .auth import User, workspace_user, admin_user
from .store import Missing, Conflict

router = APIRouter(prefix='/api/v1/workspace')

class Login(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: Annotated[str, Field(min_length=1,max_length=32)]
    password: Annotated[str, Field(min_length=1,max_length=256)]

class Review(BaseModel):
    model_config = ConfigDict(extra='forbid')
    disposition: Literal['confirmed_violation','false_positive','reviewed_no_violation']

@router.get('/status')
def status(request: Request):
    store=request.app.state.store
    return {'enabled':store is not None,'storage':store.engine if store else 'none','mode':'protected' if store else 'stateless-demo'}

@router.post('/login')
def login(payload: Login, request: Request):
    auth=request.app.state.auth
    if auth is None: raise HTTPException(409,'Protected workspace is disabled')
    token=auth.login(payload.username,payload.password)
    if token is None: raise HTTPException(401,'Invalid credentials')
    return {'access_token':token,'token_type':'bearer','expires_in':1800}

@router.get('/me')
def me(user: User=Depends(workspace_user)):
    return {'username':user.username,'role':user.role}

@router.get('/audits')
def history(request: Request, user: User=Depends(workspace_user), limit: int=Query(50,ge=1,le=100), before: int|None=Query(None,ge=1)):
    records=request.app.state.store.list(limit,before)
    return {'records':records,'next_before':records[-1]['sequence'] if len(records)==limit else None}

@router.get('/audits/{audit_id}')
def details(audit_id: str, request: Request, user: User=Depends(workspace_user)):
    try: return request.app.state.store.get(audit_id)
    except Missing: raise HTTPException(404,'Audit not found') from None

@router.post('/audits/{audit_id}/review')
def review(audit_id: str, payload: Review, request: Request, user: User=Depends(admin_user)):
    try: return request.app.state.store.resolve(audit_id,user.username,payload.disposition)
    except Missing: raise HTTPException(404,'Audit not found') from None
    except Conflict: raise HTTPException(409,'Audit is not pending review') from None

@router.get('/integrity')
def integrity(request: Request, user: User=Depends(admin_user)):
    return request.app.state.store.verify()

@router.get('/overview')
def overview(request: Request, user: User=Depends(workspace_user), limit: int=Query(250,ge=1,le=1000)):
    from .overview import summarize
    # Read one consistent, bounded result set, including latest review decisions.
    return summarize(request.app.state.store.list(limit+1),limit)
