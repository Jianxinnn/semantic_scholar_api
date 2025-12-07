"""
Deep Scholar - AI 文献深度研究系统
基于 Agno 框架的多智能体学术研究助手
"""

from deep_scholar.agents.team import deep_scholar
from deep_scholar.agents.searcher import searcher
from deep_scholar.agents.analyst import analyst
from deep_scholar.agents.writer import writer
from deep_scholar.agents.critic import critic

from deep_scholar.models.schemas import Paper, AnalysisResult, CriticFeedback
from deep_scholar.tools.scholar import search_papers, get_paper, get_citations, get_references, get_recommendations, search_author

__version__ = "0.1.0"

__all__ = [
    "deep_scholar", "searcher", "analyst", "writer", "critic",
    "Paper", "AnalysisResult", "CriticFeedback",
    "search_papers", "get_paper", "get_citations", "get_references", "get_recommendations", "search_author",
]


def research(query: str, session_id: str = None):
    """执行完整研究流程 (Team 自主决策)"""
    response = deep_scholar.run(query, session_id=session_id)
    return response.content if hasattr(response, 'content') else str(response)


def quick_search(query: str, limit: int = 20):
    """快速搜索论文 (不经过 Agent)"""
    return search_papers(query, limit=limit)
