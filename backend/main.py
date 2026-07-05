"""
Main entry point for the AI Pulse FastAPI application.
"""

import logging
from typing import Dict
from fastapi import FastAPI
from backend.app.config import settings

# Configure logging according to settings log level
logging.basicConfig(
    level=logging.getLevelName(settings.LOG_LEVEL),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("ai_pulse")

from contextlib import asynccontextmanager
from backend.scheduler import start_scheduler, stop_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize and start the APScheduler
    start_scheduler()
    yield
    # Shutdown: Stop the APScheduler gracefully
    stop_scheduler()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Production-grade AI Intelligence Platform for learners.",
    lifespan=lifespan
)


@app.get("/health")
async def health_check() -> Dict[str, str]:
    """
    Perform a system health check.

    Returns:
        Dict[str, str]: Health status metadata containing app name and version.
    """
    logger.info("Health check endpoint queried")
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION
    }
