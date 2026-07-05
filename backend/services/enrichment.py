"""
AI Enrichment Pipeline — processes normalized articles through sequential LLM enrichment stages.
"""

import logging
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from backend.ai.client import AIClient, LLMServiceError, JSONParsingError

logger = logging.getLogger("ai_pulse.services.enrichment")

# Valid topic taxonomy matching docs/09_AI_Pipeline.md Stage 8
VALID_TOPICS = frozenset({
    "LLM", "AI Agents", "Robotics", "Vision", "Speech",
    "MLOps", "Research", "Open Source", "Startups", "Funding"
})

DIFFICULTY_LEVELS = frozenset({"beginner", "intermediate", "advanced"})


@dataclass
class EnrichedArticle:
    """
    Structured output produced by the enrichment pipeline for a single normalized article.

    All fields default to safe empty values so a partial enrichment is always returnable.
    """
    # Passthrough identity fields
    title: str
    url: str
    source: str
    published_at: Any  # datetime — kept as-is from input

    # AI-generated fields
    summary: str = ""
    why_it_matters: str = ""
    tags: List[str] = field(default_factory=list)
    companies: List[str] = field(default_factory=list)
    ai_models: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    difficulty: str = "intermediate"
    reading_time: int = 3
    importance_score: int = 0
    importance_reason: str = ""

    # Pipeline audit fields
    enrichment_errors: List[str] = field(default_factory=list)
    enrichment_complete: bool = False


def _clamp_score(score: Any) -> int:
    """
    Clamp an importance score to the valid [0, 100] integer range.

    Args:
        score (Any): Raw score value from LLM (may be float, str, or int).

    Returns:
        int: Clamped integer between 0 and 100.
    """
    try:
        value = int(math.floor(float(score)))
        return max(0, min(100, value))
    except (TypeError, ValueError):
        logger.warning(f"Cannot clamp non-numeric score value '{score}', defaulting to 0.")
        return 0


def _validate_summary_response(data: Dict[str, Any]) -> bool:
    """
    Validate the LLM response from news_summarization prompt.

    Args:
        data (Dict[str, Any]): Parsed JSON dict from LLM.

    Returns:
        bool: True if valid, False otherwise.
    """
    if not isinstance(data.get("summary"), str) or not data["summary"].strip():
        return False
    if not isinstance(data.get("why_it_matters"), str) or not data["why_it_matters"].strip():
        return False
    if not isinstance(data.get("reading_time"), (int, float)):
        return False
    return True


def _validate_topic_response(data: Dict[str, Any]) -> bool:
    """
    Validate the LLM response from topic_classification prompt.

    Args:
        data (Dict[str, Any]): Parsed JSON dict from LLM.

    Returns:
        bool: True if valid, False otherwise.
    """
    topics = data.get("topics")
    if not isinstance(topics, list) or len(topics) == 0:
        return False
    # At least one topic must be from the supported taxonomy
    if not any(t in VALID_TOPICS for t in topics):
        return False
    return True


def _validate_importance_response(data: Dict[str, Any]) -> bool:
    """
    Validate the LLM response from importance_scoring prompt.

    Args:
        data (Dict[str, Any]): Parsed JSON dict from LLM.

    Returns:
        bool: True if valid, False otherwise.
    """
    score = data.get("score")
    if score is None:
        return False
    try:
        float(score)
    except (TypeError, ValueError):
        return False
    if not isinstance(data.get("reason"), str) or not data["reason"].strip():
        return False
    return True


class EnrichmentPipeline:
    """
    Modular AI enrichment pipeline that processes normalized articles through
    independent enrichment stages: summarization, topic classification, and importance scoring.

    Each stage is independently fallible — a failure in one stage logs the error and
    continues, ensuring partial enrichment is always returned and ingestion is never blocked.
    """

    def __init__(self, ai_client: Optional[AIClient] = None) -> None:
        """
        Initialize the enrichment pipeline.

        Args:
            ai_client (Optional[AIClient]): Injected AI client. Defaults to a new AIClient instance.
        """
        self.client = ai_client or AIClient()

    # ------------------------------------------------------------------
    # Stage 1: Summarization
    # ------------------------------------------------------------------

    def run_summarization(self, article: EnrichedArticle, raw_content: str) -> None:
        """
        Run the news summarization enrichment stage and update the article in-place.

        Args:
            article (EnrichedArticle): Target article to enrich.
            raw_content (str): Raw article body content.
        """
        variables = {
            "title": article.title,
            "source": article.source,
            "url": article.url,
            "raw_content": raw_content or article.title,
        }
        try:
            data = self.client.generate("news_summarization", variables)
            if not _validate_summary_response(data):
                raise ValueError(f"Summarization response failed schema validation: {data}")
            article.summary = data["summary"].strip()
            article.why_it_matters = data["why_it_matters"].strip()
            article.reading_time = max(1, int(data.get("reading_time", 3)))
            logger.info(f"Summarization complete for: '{article.title}'")
        except (LLMServiceError, JSONParsingError, ValueError, KeyError) as e:
            msg = f"Summarization failed: {str(e)}"
            logger.warning(msg)
            article.enrichment_errors.append(msg)

    # ------------------------------------------------------------------
    # Stage 2: Entity & Tag Extraction (deterministic fallback)
    # ------------------------------------------------------------------

    def run_entity_extraction(self, article: EnrichedArticle, raw_content: str) -> None:
        """
        Extract companies, AI models, and tags from raw content using the summarization context.

        This stage uses the news_summarization output combined with a light heuristic pass.
        A dedicated entity_extraction prompt can be added here in the future.

        Args:
            article (EnrichedArticle): Target article to enrich.
            raw_content (str): Raw article body content.
        """
        # Known entity word lists (deterministic — no AI required for this stage)
        known_companies = [
            "OpenAI", "Anthropic", "Google", "DeepMind", "Meta", "Microsoft",
            "Mistral", "Hugging Face", "Cohere", "Stability AI", "NVIDIA", "Apple",
            "Amazon", "IBM", "xAI", "Perplexity", "Inflection"
        ]
        known_models = [
            "GPT-4", "GPT-4o", "Claude", "Gemini", "Llama", "Mistral", "Phi",
            "Falcon", "BLOOM", "T5", "BERT", "Stable Diffusion", "DALL-E",
            "Sora", "Whisper", "PaLM", "Grok"
        ]

        content_blob = f"{article.title} {raw_content}".lower()

        article.companies = [c for c in known_companies if c.lower() in content_blob]
        article.ai_models = [m for m in known_models if m.lower() in content_blob]

        # Build a simple tag set from companies + models found
        tags: List[str] = list(set(article.companies + article.ai_models))
        if article.topics:
            tags.extend(article.topics)
        article.tags = sorted(set(tags))[:10]  # Cap at 10 tags

        logger.info(
            f"Entity extraction complete for '{article.title}': "
            f"{len(article.companies)} companies, {len(article.ai_models)} models"
        )

    # ------------------------------------------------------------------
    # Stage 3: Topic Classification
    # ------------------------------------------------------------------

    def run_topic_classification(self, article: EnrichedArticle) -> None:
        """
        Run the topic classification enrichment stage and update the article in-place.

        Args:
            article (EnrichedArticle): Target article to enrich.
        """
        variables = {
            "title": article.title,
            "source": article.source,
            "description": article.summary or article.title,
        }
        try:
            data = self.client.generate("topic_classification", variables)
            if not _validate_topic_response(data):
                raise ValueError(f"Topic classification response failed schema validation: {data}")
            # Filter returned topics against the allowed taxonomy
            article.topics = [t for t in data["topics"] if t in VALID_TOPICS][:3]
            if not article.topics:
                article.topics = ["Research"]
            logger.info(f"Topic classification complete for '{article.title}': {article.topics}")
        except (LLMServiceError, JSONParsingError, ValueError, KeyError) as e:
            msg = f"Topic classification failed: {str(e)}"
            logger.warning(msg)
            article.enrichment_errors.append(msg)
            article.topics = ["Research"]  # Safe default

    # ------------------------------------------------------------------
    # Stage 4: Importance Scoring
    # ------------------------------------------------------------------

    def run_importance_scoring(self, article: EnrichedArticle) -> None:
        """
        Run the importance scoring enrichment stage and update the article in-place.

        Args:
            article (EnrichedArticle): Target article to enrich.
        """
        variables = {
            "title": article.title,
            "source": article.source,
            "description": article.summary or article.title,
            "url": article.url,
        }
        try:
            data = self.client.generate("importance_scoring", variables)
            if not _validate_importance_response(data):
                raise ValueError(f"Importance scoring response failed schema validation: {data}")
            article.importance_score = _clamp_score(data["score"])
            article.importance_reason = data.get("reason", "").strip()
            logger.info(
                f"Importance scoring complete for '{article.title}': {article.importance_score}/100"
            )
        except (LLMServiceError, JSONParsingError, ValueError, KeyError) as e:
            msg = f"Importance scoring failed: {str(e)}"
            logger.warning(msg)
            article.enrichment_errors.append(msg)
            article.importance_score = 0

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    def enrich(self, normalized_item: Dict[str, Any]) -> EnrichedArticle:
        """
        Run the full enrichment pipeline on a single normalized article.

        Stages run sequentially. Each stage is independently fallible and logs errors without
        stopping the pipeline. A partial EnrichedArticle is always returned.

        Args:
            normalized_item (Dict[str, Any]): Normalized canonical article dict.

        Returns:
            EnrichedArticle: Structured, enriched article ready for persistence.
        """
        title = normalized_item.get("title", "")
        url = normalized_item.get("url", "")
        source = normalized_item.get("source", "")
        published_at = normalized_item.get("published_at")
        raw_content = normalized_item.get("raw_content") or normalized_item.get("description") or title

        article = EnrichedArticle(
            title=title,
            url=url,
            source=source,
            published_at=published_at,
        )

        logger.info(f"Beginning enrichment pipeline for: '{title}' [{source}]")

        # Stage 1: Summarization
        self.run_summarization(article, raw_content)

        # Stage 2: Entity & Tag Extraction
        self.run_entity_extraction(article, raw_content)

        # Stage 3: Topic Classification (uses summary from Stage 1)
        self.run_topic_classification(article)

        # Stage 4: Importance Scoring (uses summary from Stage 1)
        self.run_importance_scoring(article)

        # Mark pipeline complete only if no errors occurred
        article.enrichment_complete = len(article.enrichment_errors) == 0

        logger.info(
            f"Enrichment pipeline finished for '{title}'. "
            f"Complete: {article.enrichment_complete}. "
            f"Errors: {len(article.enrichment_errors)}."
        )
        return article
