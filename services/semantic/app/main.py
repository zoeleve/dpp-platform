import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from app import consumer, routes
from app.auth import read_key
from app.config import settings
from app.store import get_store


@asynccontextmanager
async def lifespan(app: FastAPI):
    read_key(settings.JWT_PUBLIC_KEY_FILE)  # fail at startup when the key is missing
    task = asyncio.create_task(consumer.run(get_store()))
    yield
    task.cancel()


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


Instrumentator().instrument(app).expose(app)
