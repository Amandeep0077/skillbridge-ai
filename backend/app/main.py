from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai.embeddings import get_embedding_provider
from app.ai.llm_provider import get_llm_provider
from app.api import (
    routes_analysis,
    routes_auth,
    routes_profile,
    routes_resources,
    routes_roadmap,
    routes_roles,
)
from app.core.config import get_settings
from app.data.seed_service import seed_database
from app.db.session import Base, SessionLocal, engine, init_db_extensions

logging.basicConfig(level=logging.INFO)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_extensions()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db, create_demo_user=True)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Career Skill Gap Analyzer & Personalized Learning Roadmap Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.API_V1_PREFIX
app.include_router(routes_auth.router, prefix=prefix)
app.include_router(routes_profile.router, prefix=prefix)
app.include_router(routes_roles.router, prefix=prefix)
app.include_router(routes_analysis.router, prefix=prefix)
app.include_router(routes_roadmap.router, prefix=prefix)
app.include_router(routes_resources.router, prefix=prefix)


@app.get("/health", tags=["System"])
def health_check():
    llm = get_llm_provider()
    embedder = get_embedding_provider()
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database_dialect": engine.dialect.name,
        "llm_provider": llm.provider_name,
        "ollama_model": settings.OLLAMA_MODEL,
        "embedding_provider": embedder.provider_name,
    }
