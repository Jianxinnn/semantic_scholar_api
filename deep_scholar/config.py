"""
Deep Scholar 配置管理
"""

import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    """配置类"""
    
    # LLM Settings (OpenAI-Like)
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://apis.iflow.cn/v1/chat/completions")
    llm_api_key: str = os.getenv("LLM_API_KEY", "sk-a24aff4b16a4742d0a983c263c8ca2d4")
    llm_model: str = os.getenv("LLM_MODEL", "qwen3-coder-plus")
    
    # Semantic Scholar API
    semantic_scholar_api_key: str = os.getenv("Semantic_Search_API_KEY", "")
    
    # Database Settings (for Agno Memory)
    db_file: str = os.getenv("DB_FILE", str(Path(__file__).parent / "data" / "deep_scholar.db"))
    
    # Iteration Settings
    max_iterations: int = 3
    quality_threshold: float = 0.8
    
    # Search Settings
    default_search_limit: int = 20
    max_search_limit: int = 100
    min_papers_required: int = 10
    max_papers_required: int = 30
    
    # Debug
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    show_tool_calls: bool = True


config = Config()

# 确保数据目录存在
Path(config.db_file).parent.mkdir(parents=True, exist_ok=True)
