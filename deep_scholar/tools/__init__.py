"""Semantic Scholar 工具函数"""

from deep_scholar.tools.scholar import (
    search_papers,
    get_paper,
    get_citations,
    get_references,
    get_recommendations,
    search_author,
)

__all__ = [
    "search_papers",
    "get_paper",
    "get_citations",
    "get_references",
    "get_recommendations",
    "search_author",
]
