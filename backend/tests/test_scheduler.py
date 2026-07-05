"""
Unit tests for the Background Job Scheduler.
"""

import pytest
from unittest.mock import patch, call, AsyncMock
from backend.scheduler.jobs import (
    scheduler,
    start_scheduler,
    stop_scheduler,
    setup_scheduler,
    run_ingestion_pipeline
)


def test_scheduler_registration() -> None:
    """Verify that jobs are registered correctly with proper settings (e.g., max_instances=1)."""
    if scheduler.running:
        stop_scheduler()
    
    # Ensure it's clean
    scheduler.remove_all_jobs()
    
    setup_scheduler()
    jobs = scheduler.get_jobs()
    assert len(jobs) == 1
    job = jobs[0]
    
    assert job.id == "ingestion_pipeline"
    assert job.name == "Ingestion Pipeline (Sequential)"
    assert job.max_instances == 1  # Prevents overlapping executions


@pytest.mark.asyncio
async def test_job_execution_order() -> None:
    """Verify that jobs within the pipeline execute sequentially in the correct order."""
    with patch("backend.scheduler.jobs.run_rss_collection", new_callable=AsyncMock) as mock_rss, \
         patch("backend.scheduler.jobs.run_arxiv_collection", new_callable=AsyncMock) as mock_arxiv, \
         patch("backend.scheduler.jobs.run_github_collection", new_callable=AsyncMock) as mock_github, \
         patch("backend.scheduler.jobs.run_deduplication", new_callable=AsyncMock) as mock_dedup, \
         patch("backend.scheduler.jobs.run_ai_enrichment", new_callable=AsyncMock) as mock_enrich:
        
        from unittest.mock import Mock
        manager = Mock()
        manager.attach_mock(mock_rss, "rss")
        manager.attach_mock(mock_arxiv, "arxiv")
        manager.attach_mock(mock_github, "github")
        manager.attach_mock(mock_dedup, "dedup")
        manager.attach_mock(mock_enrich, "enrich")
        
        await run_ingestion_pipeline()
        
        # Verify exact call sequence
        expected_calls = [
            call.rss(),
            call.arxiv(),
            call.github(),
            call.dedup(),
            call.enrich()
        ]
        assert manager.mock_calls == expected_calls


@pytest.mark.asyncio
async def test_scheduler_starts_and_stops() -> None:
    """Verify that the scheduler can be started and stopped correctly."""
    import asyncio
    
    if scheduler.running:
        stop_scheduler()
        await asyncio.sleep(0.1)
        
    start_scheduler()
    assert scheduler.running is True
    
    # Calling start again shouldn't crash
    start_scheduler()
    assert scheduler.running is True
    
    stop_scheduler()
    await asyncio.sleep(0.1)  # Let the event loop process the deferred shutdown
    assert scheduler.running is False
    
    # Calling stop again shouldn't crash
    stop_scheduler()
    await asyncio.sleep(0.1)
    assert scheduler.running is False
