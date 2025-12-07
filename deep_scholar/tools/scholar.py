"""
Semantic Scholar API 工具函数
精简版 - 仅保留核心功能
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from semantic_scholar_client import SemanticScholarClient
from deep_scholar.models.schemas import Paper

_client = None


def get_client() -> SemanticScholarClient:
    """获取客户端实例"""
    global _client
    if _client is None:
        _client = SemanticScholarClient()
    return _client


def _format_paper(paper: Paper, index: int = 0, brief: bool = True) -> str:
    """格式化论文输出"""
    prefix = f"### {index}. " if index else "## "
    lines = [f"{prefix}{paper.title}"]
    lines.append(f"- **ID**: `{paper.paper_id}`")
    lines.append(f"- **作者**: {', '.join(paper.authors[:3])}{'...' if len(paper.authors) > 3 else ''}")
    lines.append(f"- **年份**: {paper.year} | **引用**: {paper.citation_count}")
    if paper.venue:
        lines.append(f"- **发表**: {paper.venue}")
    if paper.tldr:
        lines.append(f"- **TLDR**: {paper.tldr}")
    if not brief and paper.abstract:
        lines.append(f"\n**摘要**: {paper.abstract}")
    return "\n".join(lines)


# ==================== 核心工具 ====================

def search_papers(
    query: str,
    year: str = None,
    min_citations: int = None,
    limit: int = 20
) -> str:
    """
    搜索学术论文
    
    Args:
        query: 搜索关键词 (支持布尔: "A AND B", 短语: '"exact phrase"')
        year: 年份范围 ("2024", "2020-2024", "2023-")
        min_citations: 最小引用数过滤
        limit: 返回数量 (max 100)
    
    Returns:
        格式化的论文列表
    """
    client = get_client()
    
    try:
        result = client.search_papers(
            query=query,
            year=year,
            min_citation_count=min_citations,
            limit=min(limit, 100),
            fields=client.DEFAULT_PAPER_FIELDS + ["tldr"]
        )
    except Exception as e:
        return f"❌ 搜索失败: {e}"
    
    papers_data = result.get("data", [])
    if not papers_data:
        return f"未找到与 '{query}' 相关的论文"
    
    papers = [Paper.from_api_response(p) for p in papers_data]
    total = result.get("total", len(papers))
    high_cited = len([p for p in papers if p.citation_count > 100])
    
    output = [f"## 检索: {query}"]
    output.append(f"总计 {total} 篇 | 返回 {len(papers)} 篇 | 高引用 {high_cited} 篇")
    if year:
        output.append(f"年份: {year}")
    output.append("")
    
    for i, paper in enumerate(papers, 1):
        output.append(_format_paper(paper, i))
        output.append("")
    
    return "\n".join(output)


def get_paper(paper_id: str) -> str:
    """
    获取论文详情
    
    Args:
        paper_id: 论文ID (S2 ID, DOI:xxx, arXiv:xxx)
    """
    client = get_client()
    
    try:
        data = client.get_paper_with_tldr(paper_id)
        paper = Paper.from_api_response(data)
        return _format_paper(paper, brief=False)
    except Exception as e:
        return f"获取论文失败: {e}"


def get_citations(paper_id: str, limit: int = 15) -> str:
    """
    获取引用该论文的文献
    
    Args:
        paper_id: 论文ID
        limit: 返回数量
    """
    client = get_client()
    
    try:
        result = client.get_paper_citations(paper_id, limit=limit)
        citations = result.get("data", [])
        
        output = [f"## 引用该论文的文献 ({len(citations)} 篇)"]
        for i, item in enumerate(citations, 1):
            citing = item.get("citingPaper", {})
            if citing:
                p = Paper.from_api_response(citing)
                output.append(f"{i}. **{p.title}** ({p.year}) - 引用: {p.citation_count}")
                output.append(f"   ID: `{p.paper_id}`")
        
        return "\n".join(output)
    except Exception as e:
        return f"获取引用失败: {e}"


def get_references(paper_id: str, limit: int = 15) -> str:
    """
    获取论文的参考文献
    
    Args:
        paper_id: 论文ID
        limit: 返回数量
    """
    client = get_client()
    
    try:
        result = client.get_paper_references(paper_id, limit=limit)
        references = result.get("data", [])
        
        output = [f"## 参考文献 ({len(references)} 篇)"]
        for i, item in enumerate(references, 1):
            cited = item.get("citedPaper", {})
            if cited:
                p = Paper.from_api_response(cited)
                output.append(f"{i}. **{p.title}** ({p.year}) - 引用: {p.citation_count}")
                output.append(f"   ID: `{p.paper_id}`")
        
        return "\n".join(output)
    except Exception as e:
        return f"获取参考文献失败: {e}"


def get_recommendations(paper_ids: list[str], limit: int = 10) -> str:
    """
    基于论文推荐相关文献
    
    Args:
        paper_ids: 论文ID列表
        limit: 返回数量
    """
    client = get_client()
    
    try:
        result = client.get_recommended_papers_from_list(
            positive_paper_ids=paper_ids,
            limit=limit
        )
        recommended = result.get("recommendedPapers", [])
        
        output = [f"## 推荐论文 (基于 {len(paper_ids)} 篇)"]
        for i, p in enumerate(recommended, 1):
            paper = Paper.from_api_response(p)
            output.append(f"{i}. **{paper.title}** ({paper.year}) - 引用: {paper.citation_count}")
            output.append(f"   ID: `{paper.paper_id}`")
            if paper.tldr:
                output.append(f"   {paper.tldr[:80]}...")
        
        return "\n".join(output)
    except Exception as e:
        return f"获取推荐失败: {e}"


def search_author(name: str, limit: int = 5) -> str:
    """
    搜索作者信息
    
    Args:
        name: 作者姓名
        limit: 返回数量
    """
    client = get_client()
    
    try:
        result = client.search_authors(name, limit=limit)
        authors = result.get("data", [])
        
        output = [f"## 作者搜索: {name}"]
        for i, author in enumerate(authors, 1):
            output.append(f"{i}. **{author.get('name', 'N/A')}**")
            output.append(f"   - 论文数: {author.get('paperCount', 0)}")
            output.append(f"   - 引用数: {author.get('citationCount', 0)}")
            output.append(f"   - h-index: {author.get('hIndex', 0)}")
        
        return "\n".join(output)
    except Exception as e:
        return f"搜索作者失败: {e}"
