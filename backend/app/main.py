from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import chat, health, workflows
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine
from app import models  # noqa: F401

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Initializing database tables")
    Base.metadata.create_all(bind=engine)
    yield
    logger.info("Application shutdown complete")


app = FastAPI(
    title="DevPilot AI API",
    summary="Backend API for the DevPilot AI developer workspace.",
    description=(
        "Backend API for DevPilot AI, including a health check, project and "
        "conversation data models, Gemini-powered chat, and a sequential "
        "Planner-Coder-Reviewer workflow with approval-gated file writes."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(workflows.router, prefix="/api")
