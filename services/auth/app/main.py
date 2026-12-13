from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from app.configs.config import settings
from app.db.database_postgre import Base, engine
from app.db.ensure_database import ensure_database
from app.routers import auth, user
from app.utils.tokens import load_keys


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_keys()
    await ensure_database()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(user.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


Instrumentator().instrument(app).expose(app)
