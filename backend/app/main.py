import logging
import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .database import engine, SessionLocal
from .models import LocalUser, Settings
from .migrations import migrate_database
from .routes.api import router
from .routes.gas import router as gas_router
from .services.security import valid_token

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
migrate_database(engine)

app = FastAPI(title="BILL PREDICTION API", description="Electricity bill estimation and baseline forecasting API.", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("BILL_PREDICTION_CORS_ORIGINS","http://localhost:5173,http://127.0.0.1:5173").split(","), allow_methods=["GET","POST","PUT","DELETE"], allow_headers=["Authorization","Content-Type"])
app.include_router(router)
app.include_router(gas_router)

@app.middleware("http")
async def optional_local_auth(request: Request, call_next):
    path=request.url.path
    exempt=path in ("/api/health","/api/auth/status","/api/auth/setup","/api/auth/login") or path.startswith("/docs") or path.startswith("/openapi") or path=="/redoc"
    if not exempt and path.startswith("/api/"):
        with SessionLocal() as db: enabled=db.get(LocalUser,1) is not None
        if enabled:
            header=request.headers.get("authorization","")
            token=header.removeprefix("Bearer ") if header.startswith("Bearer ") else ""
            if not valid_token(token): return JSONResponse({"detail":"Authentication required or session expired."},status_code=401)
    return await call_next(request)

@app.on_event("startup")
def seed_settings():
    with Session(engine) as db:
        if not db.get(Settings, 1):
            db.add(Settings(id=1)); db.commit()
