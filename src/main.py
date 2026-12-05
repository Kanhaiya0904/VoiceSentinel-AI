from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from src.api.routes import router

app = FastAPI(title="VoiceSentinel AI", version="0.3.0", description="Structured audit, multilingual intent signals, optional model triage and synthetic preflight. Not a production authorization service.")
app.include_router(router)

@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    # Do not echo untrusted transcript text or action identifiers in error responses.
    return JSONResponse(status_code=422, content={"detail": "Invalid request payload"})
