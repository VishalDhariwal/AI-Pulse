"""
APScheduler configuration and job definitions for AI Pulse.
"""

import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler

logger = logging.getLogger("ai_pulse.scheduler")

# Create a singleton scheduler instance
scheduler = AsyncIOScheduler()


async def run_rss_collection() -> None:
    """Mock job for RSS Collection."""
    logger.info("Executing RSS Collection job...")


async def run_arxiv_collection() -> None:
    """Mock job for arXiv Collection."""
    logger.info("Executing arXiv Collection job...")


async def run_github_collection() -> None:
    """Mock job for GitHub Collection."""
    logger.info("Executing GitHub Collection job...")


async def run_deduplication() -> None:
    """Mock job for Deduplication."""
    logger.info("Executing Deduplication job...")


async def run_ai_enrichment() -> None:
    """Mock job for AI Enrichment."""
    logger.info("Executing AI Enrichment job...")


async def run_ingestion_pipeline() -> None:
    """
    Executes the ingestion pipeline sequentially.
    Order:
      1. RSS Collection
      2. arXiv Collection
      3. GitHub Collection
      4. Deduplication
      5. AI Enrichment
    """
    logger.info("Starting ingestion pipeline execution...")
    try:
        await run_rss_collection()
        await run_arxiv_collection()
        await run_github_collection()
        await run_deduplication()
        await run_ai_enrichment()
        logger.info("Ingestion pipeline completed successfully.")
    except Exception as e:
        logger.error(f"Ingestion pipeline encountered an error: {e}")


def setup_scheduler() -> None:
    """
    Configure and register jobs with the scheduler.
    """
    # Run the full pipeline every 30 minutes, preventing overlapping executions
    scheduler.add_job(
        run_ingestion_pipeline,
        "interval",
        minutes=30,
        id="ingestion_pipeline",
        name="Ingestion Pipeline (Sequential)",
        max_instances=1,
        replace_existing=True,
    )


def start_scheduler() -> None:
    """Start the APScheduler if not already running."""
    if not scheduler.running:
        setup_scheduler()
        scheduler.start()
        logger.info("Scheduler started successfully.")


def stop_scheduler() -> None:
    """Stop the APScheduler gracefully."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped gracefully.")
