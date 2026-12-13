from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from sqlalchemy import text
from app.configs.config import settings
from app.routers import system, dpp_json, dpp_file, dpp_export, dpp_history, dpp_public, dpp_components, dpp_documents
from app.db.database_postgre import AsyncSessionLocal, Base, engine
from app.utils.public_link import link_published_passports
from prometheus_fastapi_instrumentator import Instrumentator
from app.utils.tokens import load_keys

app = FastAPI(title=settings.app_name)

# CORS configuration to allow communication with the Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"], # Vite & React default ports
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.on_event("startup")
async def startup():
    load_keys()
    async with engine.begin() as conn:
        # await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
        # Users moved to the auth database: owner_id is now just a number
        await conn.execute(text("ALTER TABLE dpps DROP CONSTRAINT IF EXISTS dpps_owner_id_fkey"))
    async with AsyncSessionLocal() as db:
        await link_published_passports(db)

# Routers
app.include_router(dpp_json.router)
app.include_router(dpp_history.router)
app.include_router(dpp_public.router)
app.include_router(dpp_components.router)
app.include_router(dpp_documents.router)
app.include_router(dpp_file.router)
app.include_router(dpp_export.router)
app.include_router(system.router)

# Instrument FastAPI for Prometheus
Instrumentator().instrument(app).expose(app)

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=settings.app_name,
        version="0.1.0",
        description="Digital Product Passport Management Backend",
        routes=app.routes,
    )
    # This part is crucial for removing the old security scheme
    if "components" in openapi_schema and "securitySchemes" in openapi_schema["components"]:
        if "OAuth2PasswordBearer" in openapi_schema["components"]["securitySchemes"]:
            del openapi_schema["components"]["securitySchemes"]["OAuth2PasswordBearer"]
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
