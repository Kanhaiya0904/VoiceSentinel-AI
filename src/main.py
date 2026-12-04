from fastapi import FastAPI
from src.api.routes import router

app = FastAPI(title="VoiceSentinel AI", version="0.1.0", description="Phase 1: synthetic structured event auditing. Not a production enforcement gateway.")
app.include_router(router)
