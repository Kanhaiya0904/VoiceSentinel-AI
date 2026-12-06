import os
from time import perf_counter
from threading import BoundedSemaphore
from src.monitoring.metrics import Metrics
from src.monitoring.alerts import Telegram
from src.monitoring.routes import router as monitoring_router
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from src.api.routes import router
from src.workspace.auth import configured_auth
from src.workspace.store import Store, IntegrityFailure
from src.workspace.routes import router as workspace_router
from src.lab.routes import router as lab_router
from src.voice.routes import router as voice_router

def create_app():
    app = FastAPI(title='VoiceSentinel AI', version='0.8.0', description='Synthetic voice-agent audit and protected review workspace; not a production transaction authorization service.')
    auth = configured_auth()
    app.state.auth = auth
    app.state.store = Store(os.getenv('VOICESENTINEL_DATABASE','data/workspace.sqlite3'),auth.ledger_key) if auth else None
    app.state.metrics = Metrics()
    app.state.telegram = Telegram(app.state.metrics)
    app.state.stream_slots = BoundedSemaphore(16)
    app.include_router(monitoring_router)
    app.include_router(router)
    app.include_router(workspace_router)
    app.include_router(lab_router)
    app.include_router(voice_router)

    @app.middleware("http")
    async def no_cache(request: Request, call_next):
        start = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
        finally:
            if request.url.path != "/api/v1/monitoring/metrics":
                app.state.metrics.request(status,perf_counter()-start)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={'detail':'Invalid request payload'})

    @app.exception_handler(IntegrityFailure)
    async def integrity_failure(request: Request, exc: IntegrityFailure):
        return JSONResponse(status_code=503, content={'detail':'Ledger integrity check failed; investigate before continuing'})
    return app

app = create_app()
