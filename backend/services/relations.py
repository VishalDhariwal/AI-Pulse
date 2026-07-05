"""
Relationship Graph Resolver — links enriched articles to entities in the database.

Resolves relationships between:
  - NewsArticle ↔ Company
  - NewsArticle ↔ AIModel
  - NewsArticle ↔ Tag
  - NewsArticle ↔ Category (single FK, not junction)
  - ResearchPaper ↔ Tag

Matching is done by normalized name comparison (lowercase, stripped).
Duplicate junction rows are silently ignored via primary-key uniqueness.
"""

import logging
import re
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.core import (
    AIModel,
    Category,
    Company,
    NewsArticle,
    ResearchPaper,
    Tag,
)

logger = logging.getLogger("ai_pulse.services.relations")


# ---------------------------------------------------------------------------
# Normalisation helpers
# ---------------------------------------------------------------------------

def normalize_name(name: str) -> str:
    """
    Normalize an entity name for case-insensitive, punctuation-insensitive matching.

    Args:
        name (str): Raw entity name.

    Returns:
        str: Lower-cased, whitespace-collapsed string.
    """
    if not name:
        return ""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", name.lower())
    return " ".join(cleaned.split())


def _names_match(db_name: str, candidate: str) -> bool:
    """
    Return True when the normalized form of *candidate* is a word-boundary match
    inside the normalized *db_name*, or vice versa.

    Examples:
        _names_match("OpenAI", "openai")       → True
        _names_match("GPT-4", "gpt 4")         → True
        _names_match("Google", "Google DeepMind") → True  (Google appears in candidate)

    Args:
        db_name (str): Name stored in the database.
        candidate (str): Name coming from article metadata.

    Returns:
        bool: True if the names are considered equivalent.
    """
    n_db = normalize_name(db_name)
    n_cand = normalize_name(candidate)
    if not n_db or not n_cand:
        return False
    # Exact match
    if n_db == n_cand:
        return True
    # Substring containment (handles "Google DeepMind" ↔ "Google")
    return n_db in n_cand or n_cand in n_db


# ---------------------------------------------------------------------------
# Entity resolution helpers (lookup from DB)
# ---------------------------------------------------------------------------

def resolve_company(db: Session, name: str) -> Optional[Company]:
    """
    Look up a Company by name using normalized matching.

    Args:
        db (Session): SQLAlchemy database session.
        name (str): Company name to resolve.

    Returns:
        Optional[Company]: Matched Company ORM object, or None.
    """
    rows: List[Company] = db.execute(select(Company)).scalars().all()
    for company in rows:
        if _names_match(company.name, name):
            return company
    return None


def resolve_ai_model(db: Session, name: str) -> Optional[AIModel]:
    """
    Look up an AIModel by name using normalized matching.

    Args:
        db (Session): SQLAlchemy database session.
        name (str): Model name to resolve.

    Returns:
        Optional[AIModel]: Matched AIModel ORM object, or None.
    """
    rows: List[AIModel] = db.execute(select(AIModel)).scalars().all()
    for model in rows:
        if _names_match(model.name, name):
            return model
    return None


def resolve_tag(db: Session, name: str, create_if_missing: bool = True) -> Optional[Tag]:
    """
    Look up or optionally create a Tag by name.

    Args:
        db (Session): SQLAlchemy database session.
        name (str): Tag name.
        create_if_missing (bool): If True, create the tag when not found.

    Returns:
        Optional[Tag]: Tag ORM object.
    """
    rows: List[Tag] = db.execute(select(Tag)).scalars().all()
    normalized_input = normalize_name(name)
    for tag in rows:
        if normalize_name(tag.name) == normalized_input:
            return tag
    if create_if_missing and name.strip():
        new_tag = Tag(name=name.strip())
        db.add(new_tag)
        db.flush()  # assign PK without committing
        logger.debug(f"Created new tag: '{name}'")
        return new_tag
    return None


def resolve_category(db: Session, name: str) -> Optional[Category]:
    """
    Look up a Category by name using normalized matching.

    Args:
        db (Session): SQLAlchemy database session.
        name (str): Category name.

    Returns:
        Optional[Category]: Matched Category ORM object, or None.
    """
    rows: List[Category] = db.execute(select(Category)).scalars().all()
    for cat in rows:
        if _names_match(cat.name, name):
            return cat
    return None


# ---------------------------------------------------------------------------
# Relationship linker
# ---------------------------------------------------------------------------

class RelationshipResolver:
    """
    Resolves and persists entity relationships for NewsArticles and ResearchPapers.

    Each link method is idempotent: it only appends missing relationships to the
    SQLAlchemy association list; duplicates are silently skipped because the
    many-to-many relationship uses a primary-key uniqueness constraint at the
    DB level, and SQLAlchemy's ``in`` check prevents double-appending in memory.
    """

    def __init__(self, db: Session) -> None:
        """
        Initialize the resolver with an active database session.

        Args:
            db (Session): SQLAlchemy database session.
        """
        self.db = db

    # ------------------------------------------------------------------
    # NewsArticle relationships
    # ------------------------------------------------------------------

    def link_article_companies(self, article: NewsArticle, company_names: List[str]) -> int:
        """
        Link a NewsArticle to Companies by name.

        Args:
            article (NewsArticle): Target article ORM object.
            company_names (List[str]): List of company name strings from enrichment.

        Returns:
            int: Number of new company links added.
        """
        added = 0
        for name in company_names:
            company = resolve_company(self.db, name)
            if company is None:
                logger.debug(f"Company not found in DB, skipping: '{name}'")
                continue
            if company not in article.companies:
                article.companies.append(company)
                added += 1
                logger.info(f"Linked article '{article.title[:40]}' → company '{company.name}'")
        return added

    def link_article_models(self, article: NewsArticle, model_names: List[str]) -> int:
        """
        Link a NewsArticle to AIModels by name.

        Args:
            article (NewsArticle): Target article ORM object.
            model_names (List[str]): List of model name strings from enrichment.

        Returns:
            int: Number of new model links added.
        """
        added = 0
        for name in model_names:
            ai_model = resolve_ai_model(self.db, name)
            if ai_model is None:
                logger.debug(f"AIModel not found in DB, skipping: '{name}'")
                continue
            if ai_model not in article.models:
                article.models.append(ai_model)
                added += 1
                logger.info(f"Linked article '{article.title[:40]}' → model '{ai_model.name}'")
        return added

    def link_article_tags(self, article: NewsArticle, tag_names: List[str]) -> int:
        """
        Link a NewsArticle to Tags, creating new tags if they don't exist.

        Args:
            article (NewsArticle): Target article ORM object.
            tag_names (List[str]): List of tag name strings.

        Returns:
            int: Number of new tag links added.
        """
        added = 0
        for name in tag_names:
            if not name.strip():
                continue
            tag = resolve_tag(self.db, name, create_if_missing=True)
            if tag is None:
                continue
            if tag not in article.tags:
                article.tags.append(tag)
                added += 1
                logger.info(f"Linked article '{article.title[:40]}' → tag '{tag.name}'")
        return added

    def link_article_category(self, article: NewsArticle, category_name: str) -> bool:
        """
        Assign a Category to a NewsArticle (single FK, not a junction table).

        Args:
            article (NewsArticle): Target article ORM object.
            category_name (str): Category name string.

        Returns:
            bool: True if the category was resolved and assigned, False otherwise.
        """
        if not category_name.strip():
            return False
        category = resolve_category(self.db, category_name)
        if category is None:
            logger.debug(f"Category not found in DB, skipping: '{category_name}'")
            return False
        article.category_id = category.id
        article.category = category
        logger.info(f"Assigned category '{category.name}' to article '{article.title[:40]}'")
        return True

    # ------------------------------------------------------------------
    # ResearchPaper relationships
    # ------------------------------------------------------------------

    def link_paper_tags(self, paper: ResearchPaper, tag_names: List[str]) -> int:
        """
        Link a ResearchPaper to Tags, creating new tags if they don't exist.

        Args:
            paper (ResearchPaper): Target paper ORM object.
            tag_names (List[str]): List of tag name strings.

        Returns:
            int: Number of new tag links added.
        """
        added = 0
        for name in tag_names:
            if not name.strip():
                continue
            tag = resolve_tag(self.db, name, create_if_missing=True)
            if tag is None:
                continue
            if tag not in paper.tags:
                paper.tags.append(tag)
                added += 1
                logger.info(f"Linked paper '{paper.title[:40]}' → tag '{tag.name}'")
        return added

    # ------------------------------------------------------------------
    # Convenience composite method
    # ------------------------------------------------------------------

    def resolve_article_relations(
        self,
        article: NewsArticle,
        companies: Optional[List[str]] = None,
        model_names: Optional[List[str]] = None,
        tags: Optional[List[str]] = None,
        category: Optional[str] = None,
    ) -> dict:
        """
        Run all article relationship resolution steps in one call.

        Args:
            article (NewsArticle): Target article ORM object.
            companies (Optional[List[str]]): Company names to link.
            model_names (Optional[List[str]]): AI model names to link.
            tags (Optional[List[str]]): Tag names to link/create.
            category (Optional[str]): Category name to assign.

        Returns:
            dict: Summary counts of links added per entity type.
        """
        result = {
            "companies": self.link_article_companies(article, companies or []),
            "models": self.link_article_models(article, model_names or []),
            "tags": self.link_article_tags(article, tags or []),
            "category": self.link_article_category(article, category or ""),
        }
        logger.info(
            f"Relationship resolution complete for '{article.title[:40]}': {result}"
        )
        return result
