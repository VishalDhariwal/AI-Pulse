"""
Database schema models configuration.
"""

from backend.models.base import Base
from backend.models.core import (
    User,
    Source,
    Category,
    Tag,
    NewsArticle,
    ResearchPaper,
    Company,
    AIModel,
    GitHubProject,
    Bookmark,
    DailyDigest,
    WeeklyDigest,
    article_tags,
    article_companies,
    article_models,
    paper_tags,
)
from backend.models.staging import RawIngestedItem

__all__ = [
    "Base",
    "User",
    "Source",
    "Category",
    "Tag",
    "NewsArticle",
    "ResearchPaper",
    "Company",
    "AIModel",
    "GitHubProject",
    "Bookmark",
    "DailyDigest",
    "WeeklyDigest",
    "RawIngestedItem",
    "article_tags",
    "article_companies",
    "article_models",
    "paper_tags",
]
