import asyncio
import importlib.util
from urllib.parse import urlsplit
from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool
from src.workspace.auth import admin_user, workspace_user, User
from src.workspace.overview import summarize
from .reports import csv_report,pdf_report

router=APIRouter(prefix='/api/v1/monitoring')

@router.get('/status')
def status(request:Request,user:User=Depends(workspace_user)):
    a=request.app.state.telegram
    return {'telegram_enabled':a.enabled,'telegram_auto':a.auto,'pdf_available':importlib.util.find_spec('reportlab') is not None,'stream_scope':'latest_250_persisted_audits'}

@router.post('/telegram/test')
def telegram_test(request:Request,user:User=Depends(admin_user)):
    return {'status':request.app.state.telegram.deliver('VoiceSentinel AI | Administrator test notification. No customer data.')}

@router.get('/metrics')
def metrics(request:Request,user:User=Depends(admin_user)):
    return Response(request.app.state.metrics.render(),media_type='text/plain; version=0.0.4; charset=utf-8')

@router.get('/reports/{format}')
def report(format:str,request:Request,limit:int=Query(250,ge=1,le=1000),user:User=Depends(workspace_user)):
    if format not in ('csv','pdf'): raise HTTPException(404,'Unknown report format')
    rows=request.app.state.store.list(limit+1)
    headers={'Content-Disposition':f'attachment; filename="voicesentinel-audits.{format}"','X-Report-Truncated':str(len(rows)>limit).lower()}
    if format=='csv':return Response(csv_report(rows[:limit]),media_type='text/csv',headers=headers)
    try: data=pdf_report(rows,limit)
    except ImportError: raise HTTPException(503,'Optional PDF dependencies not installed') from None
    return Response(data,media_type='application/pdf',headers=headers)

@router.websocket('/stream')
async def stream(ws:WebSocket):
    # Same-origin browser connection, authentication via first frame (not URL).
    origin=ws.headers.get('origin')
    if origin and (urlsplit(origin).scheme not in ('http','https') or urlsplit(origin).netloc!=ws.headers.get('host')):
        await ws.close(code=1008);return
    auth=ws.app.state.auth; store=ws.app.state.store
    slots=ws.app.state.stream_slots
    if auth is None or not slots.acquire(blocking=False):
        await ws.close(code=1008);return
    try:
        await ws.accept()
        try:
            token=await asyncio.wait_for(ws.receive_text(),timeout=5)
            if len(token)>4096: raise ValueError
            auth.decode(token)
        except (ValueError,HTTPException,TimeoutError):
            await ws.close(code=1008);return
        previous=None
        while True:
            try: auth.decode(token)
            except HTTPException:
                await ws.close(code=1008);return
            snap=await run_in_threadpool(lambda:summarize(store.list(251),250))
            key={k:v for k,v in snap.items() if k!='generated_at'}
            if key!=previous:
                await ws.send_json({'type':'snapshot','data':snap});previous=key
            try:
                msg=await asyncio.wait_for(ws.receive_text(),timeout=2)
                if msg!='ping': await ws.close(code=1008);return
                await ws.send_json({'type':'pong'})
                await asyncio.sleep(2)
            except TimeoutError: pass
    except WebSocketDisconnect: pass
    finally: slots.release()
