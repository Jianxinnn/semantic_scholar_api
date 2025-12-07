"""Agent 定义"""

from deep_scholar.agents.searcher import searcher
from deep_scholar.agents.analyst import analyst
from deep_scholar.agents.writer import writer
from deep_scholar.agents.critic import critic
from deep_scholar.agents.team import deep_scholar

__all__ = [
    "searcher",
    "analyst",
    "writer",
    "critic",
    "deep_scholar",
]
