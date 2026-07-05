"""
Deduplication and merging service for raw ingested items.
"""

import re
import logging
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional

logger = logging.getLogger("ai_pulse.services.deduplication")


def normalize_title(title: str) -> str:
    """
    Normalize title by converting to lowercase, removing non-alphanumeric
    characters, and stripping extra whitespace.

    Args:
        title (str): The raw title.

    Returns:
        str: The normalized title.
    """
    if not title:
        return ""
    # Convert to lowercase and replace non-alphanumeric characters with spaces
    cleaned = re.sub(r"[^a-z0-9\s]", " ", title.lower())
    # Strip extra whitespace
    return " ".join(cleaned.split())


def calculate_similarity(title1: str, title2: str) -> float:
    """
    Calculate the similarity ratio between two titles using SequenceMatcher.

    Args:
        title1 (str): First title.
        title2 (str): Second title.

    Returns:
        float: Similarity ratio between 0.0 and 1.0.
    """
    t1 = normalize_title(title1)
    t2 = normalize_title(title2)
    if not t1 or not t2:
        return 0.0
    return SequenceMatcher(None, t1, t2).ratio()


class DeduplicationService:
    """
    Deterministic deduplication service to consolidate duplicate articles
    based on canonical URLs and title similarity metrics.
    """

    def __init__(self, title_similarity_threshold: float = 0.85, time_window_hours: int = 18) -> None:
        """
        Initialize the deduplication service.

        Args:
            title_similarity_threshold (float): Threshold above which two titles are considered duplicate.
            time_window_hours (int): Timeframe in hours to search for duplicates.
        """
        self.similarity_threshold = title_similarity_threshold
        self.time_window = timedelta(hours=time_window_hours)

    def is_duplicate(self, item1: Dict[str, Any], item2: Dict[str, Any]) -> bool:
        """
        Determine if two items are duplicates based on canonical URL or title similarity.

        Args:
            item1 (Dict[str, Any]): Normalized item dictionary.
            item2 (Dict[str, Any]): Normalized item dictionary.

        Returns:
            bool: True if duplicate, False otherwise.
        """
        # 1. Identical URL check (absolute duplicate)
        url1 = item1.get("url", "").strip()
        url2 = item2.get("url", "").strip()
        if url1 and url2 and url1 == url2:
            return True

        # 2. Check timeframe window constraints
        pub1: Optional[datetime] = item1.get("published_at")
        pub2: Optional[datetime] = item2.get("published_at")
        if not pub1 or not pub2:
            return False

        time_diff = abs(pub1 - pub2)
        if time_diff > self.time_window:
            return False

        # 3. Check title similarity
        title1 = item1.get("title", "")
        title2 = item2.get("title", "")
        similarity = calculate_similarity(title1, title2)
        if similarity >= self.similarity_threshold:
            logger.info(
                f"Duplicate detected by title similarity ({similarity:.2f}): "
                f"'{title1}' and '{title2}' within time gap {time_diff}"
            )
            return True

        return False

    def merge_items(self, canonical: Dict[str, Any], duplicate: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge duplicate item values into the canonical record, preserving metadata and URLs.

        Args:
            canonical (Dict[str, Any]): The primary canonical item.
            duplicate (Dict[str, Any]): The duplicate item to merge from.

        Returns:
            Dict[str, Any]: The updated canonical item.
        """
        # Ensure source_urls list exists in metadata
        if "source_urls" not in canonical["metadata"]:
            canonical["metadata"]["source_urls"] = [canonical.get("url")]
        
        duplicate_url = duplicate.get("url")
        if duplicate_url and duplicate_url not in canonical["metadata"]["source_urls"]:
            canonical["metadata"]["source_urls"].append(duplicate_url)

        # Merge original sources tracking info in metadata
        if "original_sources" not in canonical["metadata"]:
            canonical["metadata"]["original_sources"] = [canonical.get("source")]

        duplicate_source = duplicate.get("source")
        if duplicate_source and duplicate_source not in canonical["metadata"]["original_sources"]:
            canonical["metadata"]["original_sources"].append(duplicate_source)

        # Append duplicate metadata into sources_metadata array to prevent loss of details
        if "sources_metadata" not in canonical["metadata"]:
            canonical["metadata"]["sources_metadata"] = [
                {"source": canonical.get("source"), "metadata": {k: v for k, v in canonical.get("metadata", {}).items() if k not in ("source_urls", "original_sources", "sources_metadata")}}
            ]

        clean_dup_meta = {k: v for k, v in duplicate.get("metadata", {}).items()}
        canonical["metadata"]["sources_metadata"].append(
            {"source": duplicate_source, "metadata": clean_dup_meta}
        )

        # Retain the earliest published timestamp
        pub_can = canonical.get("published_at")
        pub_dup = duplicate.get("published_at")
        if pub_can and pub_dup and pub_dup < pub_can:
            canonical["published_at"] = pub_dup

        # Retain the richer/longer description/content
        desc_can = canonical.get("description", "") or ""
        desc_dup = duplicate.get("description", "") or ""
        if len(desc_dup) > len(desc_can):
            canonical["description"] = duplicate.get("description")
            canonical["title"] = duplicate.get("title")  # Pick matching title for longer desc

        raw_can = canonical.get("raw_content", "") or ""
        raw_dup = duplicate.get("raw_content", "") or ""
        if len(raw_dup) > len(raw_can):
            canonical["raw_content"] = duplicate.get("raw_content")

        return canonical

    def deduplicate_and_merge(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Process a list of items and merge duplicates deterministically.

        Args:
            items (List[Dict[str, Any]]): Input list of normalized items.

        Returns:
            List[Dict[str, Any]]: Cleaned list of canonical entries.
        """
        if not items:
            return []

        canonical_items: List[Dict[str, Any]] = []

        for item in items:
            # Create a deep copy reference of item to prevent mutating original inputs directly
            item_copy = {k: (v.copy() if isinstance(v, dict) else (list(v) if isinstance(v, list) else v)) for k, v in item.items()}
            
            # Ensure base source_urls are initialized in metadata
            if "metadata" not in item_copy:
                item_copy["metadata"] = {}
            if "source_urls" not in item_copy["metadata"]:
                item_copy["metadata"]["source_urls"] = [item_copy.get("url")]
            if "original_sources" not in item_copy["metadata"]:
                item_copy["metadata"]["original_sources"] = [item_copy.get("source")]

            matched = False
            for canonical in canonical_items:
                if self.is_duplicate(canonical, item_copy):
                    self.merge_items(canonical, item_copy)
                    matched = True
                    break

            if not matched:
                canonical_items.append(item_copy)

        logger.info(f"Deduplication complete. Reduced {len(items)} items down to {len(canonical_items)} canonical entries.")
        return canonical_items
