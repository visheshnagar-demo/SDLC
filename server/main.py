from contextlib import asynccontextmanager
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from server.config import settings
from server.database import SessionLocal, init_db, seed_data
from server.routers.auth import router as auth_router
from server.routers.portals import doctor_router, patient_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB Schema and Seed initial users
    init_db()
    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Doctor and Patient Role-Based Authentication & Portal API",
    lifespan=lifespan,
)

# CORS Middleware for full-stack integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth_router)
app.include_router(doctor_router)
app.include_router(patient_router)


@app.get("/health", response_model=dict, tags=["Health"])
def health_check():
    return {"status": "ok", "app": settings.PROJECT_NAME}


@app.get("/api/v1/health", response_model=dict, tags=["Health"])
def api_health_check():
    return {"status": "healthy", "service": "auth-service"}
