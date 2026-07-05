"""
Digest Generation Service — produces Daily and Weekly AI news digests.

Workflow:
  1. Accept a list of enriched article dicts (from EnrichmentPipeline).
  2. Filter and rank by importance_score.
  3. Extract trending companies and models across the batch.
  4. Build prompt variables and call the AI client.
  5. Validate the returned JSON against required schema fields.
  6. Persist the result via the DailyDigest / WeeklyDigest SQLAlchemy models.
"""

import logging
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.ai.client import AIClient, JSONParsingError, LLMServiceError
from backend.models.core import DailyDigest, WeeklyDigest

logger = logging.getLogger("ai_pulse.services.digest")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DAILY_TOP_N: int = 10        # Max stories included in a daily digest
WEEKLY_TOP_N: int = 20       # Max stories included in a weekly digest
MIN_IMPORTANCE: int = 0      # Minimum importance score to include a story
TRENDING_TOP_N: int = 5      # Number of trending companies / models to surface


# ---------------------------------------------------------------------------
# Required schema fields for AI response validation
# ---------------------------------------------------------------------------

DAILY_REQUIRED_FIELDS = {
    "title", "introduction", "highlights",
    "trending_companies", "trending_models",
    "research_highlights", "closing_summary"
}

WEEKLY_REQUIRED_FIELDS = {
    "title", "week_label", "date_range", "introduction",
    "major_releases", "research_highlights",
    "trending_companies", "trending_models",
    "industry_themes", "company_highlights", "closing_summary"
}


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def _rank_articles(articles: List[Dict[str, Any]], top_n: int) -> List[Dict[str, Any]]:
    """
    Sort articles by importance_score descending and return the top N.

    Args:
        articles (List[Dict[str, Any]]): Enriched article dicts.
        top_n (int): Maximum number to return.

    Returns:
        List[Dict[str, Any]]: Ranked slice of articles.
    """
    filtered = [a for a in articles if a.get("importance_score", 0) >= MIN_IMPORTANCE]
    sorted_articles = sorted(filtered, key=lambda a: a.get("importance_score", 0), reverse=True)
    return sorted_articles[:top_n]


def _group_by_category(articles: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    Group enriched articles by their primary topic/category.

    Args:
        articles (List[Dict[str, Any]]): Enriched article dicts.

    Returns:
        Dict[str, List[Dict[str, Any]]]: Mapping of category → articles.
    """
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for article in articles:
        topics = article.get("topics") or ["Uncategorized"]
        primary_topic = topics[0] if topics else "Uncategorized"
        groups.setdefault(primary_topic, []).append(article)
    return groups


def _extract_trending(
    articles: List[Dict[str, Any]], field_key: str, top_n: int = TRENDING_TOP_N
) -> List[str]:
    """
    Extract the most frequently appearing entities across enriched articles.

    Args:
        articles (List[Dict[str, Any]]): Enriched article dicts.
        field_key (str): Dict key holding a list of entity names (e.g. "companies").
        top_n (int): Number of top entities to return.

    Returns:
        List[str]: Most common entity names, sorted by frequency.
    """
    counter: Counter = Counter()
    for article in articles:
        entities = article.get(field_key) or []
        counter.update(entities)
    return [name for name, _ in counter.most_common(top_n)]


def _format_articles_text(articles: List[Dict[str, Any]]) -> str:
    """
    Serialize a ranked article list into a readable text block for prompt injection.

    Args:
        articles (List[Dict[str, Any]]): Ranked article dicts.

    Returns:
        str: Formatted multi-line string.
    """
    lines = []
    for i, article in enumerate(articles, start=1):
        title = article.get("title", "Untitled")
        source = article.get("source", "Unknown")
        url = article.get("url", "")
        summary = article.get("summary") or article.get("description") or ""
        score = article.get("importance_score", 0)
        lines.append(
            f"{i}. [{score}/100] {title}\n"
            f"   Source: {source} | URL: {url}\n"
            f"   {summary}"
        )
    return "\n\n".join(lines)


def _validate_schema(data: Dict[str, Any], required_fields: set) -> bool:
    """
    Validate that all required top-level keys are present and non-empty.

    Args:
        data (Dict[str, Any]): Parsed LLM response dict.
        required_fields (set): Set of required key names.

    Returns:
        bool: True if all required keys are present and truthy, False otherwise.
    """
    for field_name in required_fields:
        val = data.get(field_name)
        if val is None:
            logger.warning(f"Digest schema validation failed: missing field '{field_name}'")
            return False
        if isinstance(val, (str, list, dict)) and not val:
            logger.warning(f"Digest schema validation failed: empty field '{field_name}'")
            return False
    return True


# ---------------------------------------------------------------------------
# Digest dataclasses (returned to callers; not ORM models)
# ---------------------------------------------------------------------------

@dataclass
class DigestResult:
    """
    Result object returned by the digest service for both daily and weekly digests.
    """
    digest_type: str              # "daily" or "weekly"
    label: str                    # date string or week_label
    content: Dict[str, Any]       # Full AI-generated content dict
    persisted: bool = False       # True when successfully saved to DB
    errors: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# DigestService
# ---------------------------------------------------------------------------

class DigestService:
    """
    Generates and persists Daily and Weekly AI news digests.

    Each digest generation step is independently fallible — failures are logged
    and a DigestResult with persisted=False is returned rather than crashing.
    """

    def __init__(
        self,
        db: Optional[Session] = None,
        ai_client: Optional[AIClient] = None,
    ) -> None:
        """
        Initialize the DigestService.

        Args:
            db (Optional[Session]): SQLAlchemy session for persistence.
                                    If None, persistence is skipped.
            ai_client (Optional[AIClient]): AI client for LLM calls.
                                            Defaults to a new AIClient instance.
        """
        self.db = db
        self.client = ai_client or AIClient()

    # ------------------------------------------------------------------
    # Daily Digest
    # ------------------------------------------------------------------

    def generate_daily(
        self, articles: List[Dict[str, Any]], digest_date: Optional[date] = None
    ) -> DigestResult:
        """
        Generate a Daily Digest from a list of enriched articles.

        Args:
            articles (List[Dict[str, Any]]): Enriched article dicts.
            digest_date (Optional[date]): Target date. Defaults to today.

        Returns:
            DigestResult: The generated digest with persistence status.
        """
        target_date = digest_date or date.today()
        label = target_date.isoformat()
        result = DigestResult(digest_type="daily", label=label, content={})

        if not articles:
            msg = f"No articles provided for daily digest on {label}"
            logger.warning(msg)
            result.errors.append(msg)
            return result

        ranked = _rank_articles(articles, DAILY_TOP_N)
        trending_companies = _extract_trending(ranked, "companies")
        trending_models = _extract_trending(ranked, "ai_models")
        articles_text = _format_articles_text(ranked)

        variables = {
            "digest_date": target_date.strftime("%B %-d, %Y"),
            "articles_text": articles_text,
            "trending_companies": ", ".join(trending_companies) or "N/A",
            "trending_models": ", ".join(trending_models) or "N/A",
        }

        try:
            data = self.client.generate("daily_digest", variables)
        except (LLMServiceError, JSONParsingError) as e:
            msg = f"AI client failed to generate daily digest: {e}"
            logger.error(msg)
            result.errors.append(msg)
            return result

        if not _validate_schema(data, DAILY_REQUIRED_FIELDS):
            msg = "Daily digest AI response failed schema validation."
            logger.error(msg)
            result.errors.append(msg)
            return result

        result.content = data
        logger.info(f"Daily digest generated successfully for {label}: '{data.get('title', '')}'")

        if self.db is not None:
            result.persisted = self._persist_daily(target_date, data, result)

        return result

    def _persist_daily(
        self, digest_date: date, content: Dict[str, Any], result: DigestResult
    ) -> bool:
        """
        Upsert a DailyDigest row into the database.

        Args:
            digest_date (date): The digest date.
            content (Dict[str, Any]): AI-generated content dict.
            result (DigestResult): Result object for error tracking.

        Returns:
            bool: True if persisted successfully.
        """
        try:
            existing = self.db.execute(
                select(DailyDigest).where(DailyDigest.digest_date == digest_date)
            ).scalar_one_or_none()

            if existing:
                existing.content_json = content
                logger.info(f"Updated existing daily digest for {digest_date}")
            else:
                new_digest = DailyDigest(digest_date=digest_date, content_json=content)
                self.db.add(new_digest)
                logger.info(f"Created new daily digest for {digest_date}")

            self.db.commit()
            return True
        except Exception as e:
            msg = f"Failed to persist daily digest: {e}"
            logger.error(msg)
            result.errors.append(msg)
            self.db.rollback()
            return False

    # ------------------------------------------------------------------
    # Weekly Digest
    # ------------------------------------------------------------------

    def generate_weekly(
        self,
        articles: List[Dict[str, Any]],
        week_label: Optional[str] = None,
        date_range: Optional[str] = None,
    ) -> DigestResult:
        """
        Generate a Weekly Digest from a list of enriched articles.

        Args:
            articles (List[Dict[str, Any]]): Enriched article dicts from the week.
            week_label (Optional[str]): ISO week label e.g. "2026-W27".
                                        Defaults to current ISO week.
            date_range (Optional[str]): Human-readable date range for display.

        Returns:
            DigestResult: The generated digest with persistence status.
        """
        if week_label is None:
            today = date.today()
            iso_cal = today.isocalendar()
            week_label = f"{iso_cal.year}-W{iso_cal.week:02d}"

        if date_range is None:
            today = date.today()
            week_start = today - timedelta(days=today.weekday())
            week_end = week_start + timedelta(days=6)
            date_range = (
                f"{week_start.strftime('%B %-d')} – {week_end.strftime('%B %-d, %Y')}"
            )

        result = DigestResult(digest_type="weekly", label=week_label, content={})

        if not articles:
            msg = f"No articles provided for weekly digest {week_label}"
            logger.warning(msg)
            result.errors.append(msg)
            return result

        ranked = _rank_articles(articles, WEEKLY_TOP_N)
        trending_companies = _extract_trending(ranked, "companies")
        trending_models = _extract_trending(ranked, "ai_models")
        articles_text = _format_articles_text(ranked)

        variables = {
            "week_label": week_label,
            "date_range": date_range,
            "articles_text": articles_text,
            "trending_companies": ", ".join(trending_companies) or "N/A",
            "trending_models": ", ".join(trending_models) or "N/A",
            "total_stories": str(len(articles)),
        }

        try:
            data = self.client.generate("weekly_digest", variables)
        except (LLMServiceError, JSONParsingError) as e:
            msg = f"AI client failed to generate weekly digest: {e}"
            logger.error(msg)
            result.errors.append(msg)
            return result

        if not _validate_schema(data, WEEKLY_REQUIRED_FIELDS):
            msg = "Weekly digest AI response failed schema validation."
            logger.error(msg)
            result.errors.append(msg)
            return result

        result.content = data
        logger.info(f"Weekly digest generated successfully for {week_label}: '{data.get('title', '')}'")

        if self.db is not None:
            result.persisted = self._persist_weekly(week_label, data, result)

        return result

    def _persist_weekly(
        self, week_label: str, content: Dict[str, Any], result: DigestResult
    ) -> bool:
        """
        Upsert a WeeklyDigest row into the database.

        Args:
            week_label (str): ISO week label (unique key).
            content (Dict[str, Any]): AI-generated content dict.
            result (DigestResult): Result object for error tracking.

        Returns:
            bool: True if persisted successfully.
        """
        try:
            existing = self.db.execute(
                select(WeeklyDigest).where(WeeklyDigest.week_label == week_label)
            ).scalar_one_or_none()

            if existing:
                existing.content_json = content
                logger.info(f"Updated existing weekly digest for {week_label}")
            else:
                new_digest = WeeklyDigest(week_label=week_label, content_json=content)
                self.db.add(new_digest)
                logger.info(f"Created new weekly digest for {week_label}")

            self.db.commit()
            return True
        except Exception as e:
            msg = f"Failed to persist weekly digest: {e}"
            logger.error(msg)
            result.errors.append(msg)
            self.db.rollback()
            return False
