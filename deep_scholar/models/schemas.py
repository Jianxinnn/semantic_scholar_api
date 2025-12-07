"""Pydantic 数据模型"""

from typing import Optional
from pydantic import BaseModel, Field


class Paper(BaseModel):
    """论文数据"""
    paper_id: str = ""
    title: str = ""
    authors: list[str] = Field(default_factory=list)
    year: int = 0
    venue: Optional[str] = None
    abstract: Optional[str] = None
    citation_count: int = 0
    tldr: Optional[str] = None
    doi: Optional[str] = None
    pdf_url: Optional[str] = None
    fields: list[str] = Field(default_factory=list)
    
    @classmethod
    def from_api_response(cls, data: dict) -> "Paper":
        """从 API 响应构建"""
        authors = [a.get("name", "") for a in data.get("authors", []) if a.get("name")]
        tldr = data.get("tldr", {}).get("text") if data.get("tldr") else None
        pdf_url = data.get("openAccessPdf", {}).get("url") if data.get("openAccessPdf") else None
        doi = data.get("externalIds", {}).get("DOI") if data.get("externalIds") else None
        
        return cls(
            paper_id=data.get("paperId", ""),
            title=data.get("title", ""),
            authors=authors,
            year=data.get("year", 0) or 0,
            venue=data.get("venue", ""),
            abstract=data.get("abstract", ""),
            citation_count=data.get("citationCount", 0) or 0,
            tldr=tldr,
            doi=doi,
            pdf_url=pdf_url,
            fields=data.get("fieldsOfStudy", []) or []
        )


class AnalysisResult(BaseModel):
    """分析结果"""
    summary: str = ""
    key_findings: list[str] = Field(default_factory=list)
    research_gaps: list[str] = Field(default_factory=list)
    trends: list[str] = Field(default_factory=list)
    recommended_papers: list[str] = Field(default_factory=list)


class CriticFeedback(BaseModel):
    """评估反馈"""
    passed: bool = False
    score: float = 0.0
    issues: list[str] = Field(default_factory=list)
    action: str = ""
