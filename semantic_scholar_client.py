"""
Semantic Scholar API 客户端
提供与 Semantic Scholar API 交互的核心功能
"""
import os
import time
import requests
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
import random

load_dotenv()


class SemanticScholarClient:
    """Semantic Scholar API 客户端"""
    
    BASE_URL = "https://api.semanticscholar.org/graph/v1"
    
    # ===================== 所有可用的论文字段 =====================
    # 基本信息
    #   paperId          - Semantic Scholar 论文 ID
    #   corpusId         - Semantic Scholar Corpus ID
    #   externalIds      - 外部 ID (DOI, ArXiv, MAG, ACL, PubMed, PubMedCentral, DBLP, CorpusId)
    #   url              - Semantic Scholar 论文页面 URL
    #   title            - 论文标题
    #   abstract         - 论文摘要
    #   tldr             - AI 生成的论文摘要 (TL;DR - Too Long; Didn't Read)
    #
    # 发表信息
    #   venue            - 发表场所 (期刊/会议名称)
    #   publicationVenue - 发表场所详细信息 (id, name, type, url, alternate_names, issn)
    #   year             - 发表年份
    #   publicationDate  - 发表日期 (YYYY-MM-DD 格式)
    #   journal          - 期刊信息 (name, pages, volume)
    #   publicationTypes - 出版类型列表 (Review, JournalArticle, Conference, etc.)
    #
    # 引用信息
    #   referenceCount           - 参考文献数量
    #   citationCount            - 被引用次数
    #   influentialCitationCount - 有影响力的引用次数
    #   citations                - 引用该论文的论文列表 (需要嵌套字段)
    #   references               - 该论文引用的论文列表 (需要嵌套字段)
    #   citationStyles           - 引用格式 (bibtex)
    #
    # 作者信息
    #   authors          - 作者列表 (可嵌套: authorId, name, url, affiliations, homepage, paperCount, citationCount, hIndex)
    #
    # 开放获取
    #   isOpenAccess     - 是否开放获取
    #   openAccessPdf    - 开放获取 PDF 信息 (url, status)
    #
    # 分类信息
    #   fieldsOfStudy    - 研究领域列表
    #   s2FieldsOfStudy  - Semantic Scholar 研究领域 (category, source)
    #
    # 嵌入向量
    #   embedding        - 论文的 SPECTER/SPECTER2 嵌入向量 (用于相似度计算)
    # =============================================================
    
    # 默认返回的论文字段
    DEFAULT_PAPER_FIELDS = [
        "paperId", "externalIds", "title", "abstract", "venue", 
        "year", "referenceCount", "citationCount", "influentialCitationCount",
        "isOpenAccess", "openAccessPdf", "fieldsOfStudy", "authors",
        "publicationDate", "journal", "publicationTypes"
    ]
    
    # 完整的论文字段 (不含嵌套和大型字段)
    ALL_PAPER_FIELDS = [
        "paperId", "corpusId", "externalIds", "url", "title", "abstract", "tldr",
        "venue", "publicationVenue", "year", "publicationDate", "journal", "publicationTypes",
        "referenceCount", "citationCount", "influentialCitationCount", "citationStyles",
        "authors", "isOpenAccess", "openAccessPdf", "fieldsOfStudy", "s2FieldsOfStudy"
    ]
    
    # 作者嵌套字段
    AUTHOR_FIELDS = [
        "authorId", "name", "url", "affiliations", "homepage", 
        "paperCount", "citationCount", "hIndex"
    ]
    
    # 速率限制：每秒最多 1 个请求
    RATE_LIMIT_INTERVAL = 1.0  # 秒
    
    def __init__(self, api_key: Optional[str] = None):
        """
        初始化客户端
        
        Args:
            api_key: Semantic Scholar API 密钥，如果不提供则从环境变量读取
        """
        self.api_key = api_key or os.getenv("Semantic_Search_API_KEY")
        if not self.api_key:
            raise ValueError("未找到 API 密钥，请设置 Semantic_Search_API_KEY 环境变量")
        
        self.session = requests.Session()
        self.session.headers.update({
            "x-api-key": self.api_key,
            "Content-Type": "application/json"
        })
        
        # 上次请求时间，用于速率限制
        self._last_request_time = 0.0
    
    def _wait_for_rate_limit(self):
        """等待以满足速率限制"""
        elapsed = time.time() - self._last_request_time
        # add random delay from 0.5-2 seconds to avoid strict rate limiting
        random_delay = random.uniform(0.5, 2.0)
        if elapsed < self.RATE_LIMIT_INTERVAL:
            sleep_time = self.RATE_LIMIT_INTERVAL - elapsed + random_delay
            time.sleep(sleep_time)
        self._last_request_time = time.time()
    
    def _make_request(self, method: str, endpoint: str, params: Optional[Dict] = None, 
                      data: Optional[Dict] = None) -> Dict[str, Any]:
        """发送 API 请求（带速率限制，每秒最多 1 个请求）"""
        url = f"{self.BASE_URL}{endpoint}"
        
        # 速率限制
        self._wait_for_rate_limit()
        
        try:
            response = self.session.request(method, url, params=params, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            print(f"HTTP 错误: {e}")
            print(f"响应内容: {e.response.text if e.response else 'N/A'}")
            raise
        except requests.exceptions.RequestException as e:
            print(f"请求错误: {e}")
            raise
    
    def get_paper_by_id(self, paper_id: str, fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        通过论文 ID 获取论文详情
        
        Args:
            paper_id: 论文 ID，支持 S2 Paper ID、DOI、ArXiv ID、MAG ID、ACL ID、PubMed ID、Corpus ID
                      例如: "DOI:10.1038/s41586-021-03819-2" 或 "649def34f8be52c8b66281af98ae884c09aef38b"
            fields: 需要返回的字段列表
        
        Returns:
            论文详情字典
        """
        fields = fields or self.DEFAULT_PAPER_FIELDS
        params = {"fields": ",".join(fields)}
        return self._make_request("GET", f"/paper/{paper_id}", params=params)
    
    def get_paper_by_doi(self, doi: str, fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        通过 DOI 获取论文详情
        
        Args:
            doi: 论文的 DOI，例如 "10.1038/s41586-021-03819-2"
            fields: 需要返回的字段列表
        
        Returns:
            论文详情字典
        """
        return self.get_paper_by_id(f"DOI:{doi}", fields)
    
    def search_papers(self, query: str, fields: Optional[List[str]] = None,
                      offset: int = 0, limit: int = 10,
                      year: Optional[str] = None,
                      venue: Optional[str] = None,
                      fields_of_study: Optional[List[str]] = None,
                      open_access_pdf: Optional[bool] = None,
                      min_citation_count: Optional[int] = None,
                      publication_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        搜索论文
        
        Args:
            query: 搜索关键词
            fields: 需要返回的字段列表
            offset: 结果偏移量
            limit: 返回结果数量（最大100）
            year: 年份过滤，支持格式: "2019", "2016-2020", "2010-", "-2015"
            venue: 期刊/会议过滤
            fields_of_study: 研究领域过滤
            open_access_pdf: 是否只返回开放获取的论文
            min_citation_count: 最小引用数
            publication_types: 出版类型过滤，如 ["JournalArticle", "Conference"]
        
        Returns:
            搜索结果字典，包含 total 和 data 字段
        """
        fields = fields or self.DEFAULT_PAPER_FIELDS
        
        params = {
            "query": query,
            "fields": ",".join(fields),
            "offset": offset,
            "limit": min(limit, 100)  # API 限制最大100
        }
        
        if year:
            params["year"] = year
        if venue:
            params["venue"] = venue
        if fields_of_study:
            params["fieldsOfStudy"] = ",".join(fields_of_study)
        if open_access_pdf is not None:
            params["openAccessPdf"] = str(open_access_pdf).lower()
        if min_citation_count is not None:
            params["minCitationCount"] = min_citation_count
        if publication_types:
            params["publicationTypes"] = ",".join(publication_types)
        
        return self._make_request("GET", "/paper/search", params=params)
    
    def search_by_title(self, title: str, **kwargs) -> Dict[str, Any]:
        """
        通过论文标题搜索
        
        Args:
            title: 论文标题或部分标题
            **kwargs: 传递给 search_papers 的其他参数
        
        Returns:
            搜索结果
        """
        return self.search_papers(title, **kwargs)
    
    def search_by_keywords(self, keywords: List[str], **kwargs) -> Dict[str, Any]:
        """
        通过关键词搜索论文
        
        Args:
            keywords: 关键词列表
            **kwargs: 传递给 search_papers 的其他参数
        
        Returns:
            搜索结果
        """
        query = " ".join(keywords)
        return self.search_papers(query, **kwargs)
    
    def search_by_journal(self, journal_name: str, query: str = "", **kwargs) -> Dict[str, Any]:
        """
        在指定期刊中搜索论文
        
        Args:
            journal_name: 期刊名称
            query: 额外的搜索关键词（可选）
            **kwargs: 传递给 search_papers 的其他参数
        
        Returns:
            搜索结果
        """
        # 如果没有提供查询词，使用期刊名作为查询
        search_query = query if query else journal_name
        return self.search_papers(search_query, venue=journal_name, **kwargs)
    
    def search_by_date(self, query: str, start_year: Optional[int] = None, 
                       end_year: Optional[int] = None, **kwargs) -> Dict[str, Any]:
        """
        按日期范围搜索论文
        
        Args:
            query: 搜索关键词
            start_year: 起始年份
            end_year: 结束年份
            **kwargs: 传递给 search_papers 的其他参数
        
        Returns:
            搜索结果
        """
        if start_year and end_year:
            year = f"{start_year}-{end_year}"
        elif start_year:
            year = f"{start_year}-"
        elif end_year:
            year = f"-{end_year}"
        else:
            year = None
        
        return self.search_papers(query, year=year, **kwargs)
    
    def get_paper_citations(self, paper_id: str, fields: Optional[List[str]] = None,
                            offset: int = 0, limit: int = 100) -> Dict[str, Any]:
        """
        获取引用该论文的论文列表
        
        Args:
            paper_id: 论文 ID
            fields: 需要返回的字段
            offset: 偏移量
            limit: 返回数量
        
        Returns:
            引用论文列表
        """
        fields = fields or self.DEFAULT_PAPER_FIELDS
        params = {
            "fields": ",".join(fields),
            "offset": offset,
            "limit": min(limit, 1000)
        }
        return self._make_request("GET", f"/paper/{paper_id}/citations", params=params)
    
    def get_paper_references(self, paper_id: str, fields: Optional[List[str]] = None,
                             offset: int = 0, limit: int = 100) -> Dict[str, Any]:
        """
        获取该论文引用的论文列表
        
        Args:
            paper_id: 论文 ID
            fields: 需要返回的字段
            offset: 偏移量
            limit: 返回数量
        
        Returns:
            参考文献列表
        """
        fields = fields or self.DEFAULT_PAPER_FIELDS
        params = {
            "fields": ",".join(fields),
            "offset": offset,
            "limit": min(limit, 1000)
        }
        return self._make_request("GET", f"/paper/{paper_id}/references", params=params)
    
    def batch_get_papers(self, paper_ids: List[str], fields: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        批量获取论文详情
        
        Args:
            paper_ids: 论文 ID 列表（最多500个）
            fields: 需要返回的字段
        
        Returns:
            论文详情列表
        """
        fields = fields or self.DEFAULT_PAPER_FIELDS
        params = {"fields": ",".join(fields)}
        data = {"ids": paper_ids[:500]}  # API 限制最多500个
        return self._make_request("POST", "/paper/batch", params=params, data=data)
    
    def get_author(self, author_id: str, fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        获取作者详情
        
        Args:
            author_id: 作者 ID
            fields: 需要返回的字段
        
        Returns:
            作者详情
        """
        default_fields = ["authorId", "name", "affiliations", "paperCount", "citationCount", "hIndex"]
        fields = fields or default_fields
        params = {"fields": ",".join(fields)}
        return self._make_request("GET", f"/author/{author_id}", params=params)
    
    def search_authors(self, query: str, offset: int = 0, limit: int = 10,
                       fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        搜索作者
        
        Args:
            query: 作者名称
            offset: 偏移量
            limit: 返回数量
            fields: 需要返回的字段
        
        Returns:
            作者搜索结果
        """
        default_fields = ["authorId", "name", "affiliations", "paperCount", "citationCount", "hIndex"]
        fields = fields or default_fields
        params = {
            "query": query,
            "fields": ",".join(fields),
            "offset": offset,
            "limit": min(limit, 1000)
        }
        return self._make_request("GET", "/author/search", params=params)
    
    def get_paper_with_tldr(self, paper_id: str) -> Dict[str, Any]:
        """
        获取论文详情，包含 AI 生成的 TLDR 摘要
        
        Args:
            paper_id: 论文 ID
        
        Returns:
            包含 tldr 的论文详情
        """
        fields = self.DEFAULT_PAPER_FIELDS + ["tldr"]
        return self.get_paper_by_id(paper_id, fields=fields)
    
    def get_paper_with_embedding(self, paper_id: str) -> Dict[str, Any]:
        """
        获取论文详情，包含 SPECTER2 嵌入向量
        
        Args:
            paper_id: 论文 ID
        
        Returns:
            包含 embedding 的论文详情
        """
        fields = ["paperId", "title", "embedding"]
        return self.get_paper_by_id(paper_id, fields=fields)
    
    def get_paper_bibtex(self, paper_id: str) -> str:
        """
        获取论文的 BibTeX 引用格式
        
        Args:
            paper_id: 论文 ID
        
        Returns:
            BibTeX 格式字符串
        """
        result = self.get_paper_by_id(paper_id, fields=["citationStyles"])
        styles = result.get("citationStyles", {})
        return styles.get("bibtex", "")
    
    def get_paper_full_details(self, paper_id: str) -> Dict[str, Any]:
        """
        获取论文的完整详情（包含所有可用字段）
        
        Args:
            paper_id: 论文 ID
        
        Returns:
            完整的论文详情
        """
        return self.get_paper_by_id(paper_id, fields=self.ALL_PAPER_FIELDS)
    
    def get_recommended_papers(self, paper_id: str, limit: int = 10, 
                                fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        获取基于单篇论文的推荐论文
        
        Args:
            paper_id: 论文 ID
            limit: 返回数量
            fields: 需要返回的字段
        
        Returns:
            推荐论文列表
        """
        fields = fields or self.DEFAULT_PAPER_FIELDS
        # 使用 Recommendations API
        url = f"https://api.semanticscholar.org/recommendations/v1/papers/forpaper/{paper_id}"
        params = {
            "fields": ",".join(fields),
            "limit": limit
        }
        
        # 速率限制
        self._wait_for_rate_limit()
        
        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"获取推荐失败: {e}")
            raise
    
    def get_recommended_papers_from_list(self, positive_paper_ids: List[str], 
                                          negative_paper_ids: List[str] = None,
                                          limit: int = 10,
                                          fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        基于多篇论文获取推荐（正向和负向）
        
        Args:
            positive_paper_ids: 正向参考论文 ID 列表（最多100个）
            negative_paper_ids: 负向参考论文 ID 列表（可选）
            limit: 返回数量
            fields: 需要返回的字段
        
        Returns:
            推荐论文列表
        """
        fields = fields or self.DEFAULT_PAPER_FIELDS
        url = "https://api.semanticscholar.org/recommendations/v1/papers/"
        params = {"fields": ",".join(fields), "limit": limit}
        data = {"positivePaperIds": positive_paper_ids[:100]}
        if negative_paper_ids:
            data["negativePaperIds"] = negative_paper_ids[:100]
        
        # 速率限制
        self._wait_for_rate_limit()
        
        try:
            response = self.session.post(url, params=params, json=data)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"获取推荐失败: {e}")
            raise


def format_paper(paper: Dict[str, Any], show_full: bool = False) -> str:
    """格式化输出论文信息"""
    lines = []
    lines.append(f"📄 标题: {paper.get('title', 'N/A')}")
    
    authors = paper.get('authors', [])
    if authors:
        author_names = [a.get('name', '') for a in authors[:5]]
        if len(authors) > 5:
            author_names.append(f"等 {len(authors)} 位作者")
        lines.append(f"👥 作者: {', '.join(author_names)}")
    
    lines.append(f"📅 年份: {paper.get('year', 'N/A')}")
    
    # 发表日期
    pub_date = paper.get('publicationDate')
    if pub_date and show_full:
        lines.append(f"📆 发表日期: {pub_date}")
    
    journal = paper.get('journal')
    if journal:
        journal_info = journal.get('name', 'N/A')
        if journal.get('volume'):
            journal_info += f", Vol. {journal['volume']}"
        if journal.get('pages'):
            journal_info += f", pp. {journal['pages']}"
        lines.append(f"📰 期刊: {journal_info}")
    
    venue = paper.get('venue')
    if venue:
        lines.append(f"🏛️ 发表场所: {venue}")
    
    # 发表场所详情
    pub_venue = paper.get('publicationVenue')
    if pub_venue and show_full:
        venue_type = pub_venue.get('type', '')
        issn = pub_venue.get('issn', '')
        if venue_type:
            lines.append(f"   类型: {venue_type}")
        if issn:
            lines.append(f"   ISSN: {issn}")
    
    external_ids = paper.get('externalIds', {})
    if external_ids.get('DOI'):
        lines.append(f"🔗 DOI: {external_ids['DOI']}")
    if show_full:
        if external_ids.get('ArXiv'):
            lines.append(f"   ArXiv: {external_ids['ArXiv']}")
        if external_ids.get('PubMed'):
            lines.append(f"   PubMed: {external_ids['PubMed']}")
    
    lines.append(f"📊 引用数: {paper.get('citationCount', 'N/A')}")
    
    # 有影响力的引用
    influential = paper.get('influentialCitationCount')
    if influential and show_full:
        lines.append(f"   有影响力引用: {influential}")
    
    # 参考文献数
    ref_count = paper.get('referenceCount')
    if ref_count and show_full:
        lines.append(f"📚 参考文献数: {ref_count}")
    
    lines.append(f"🆔 Paper ID: {paper.get('paperId', 'N/A')}")
    
    # URL
    url = paper.get('url')
    if url and show_full:
        lines.append(f"🌐 URL: {url}")
    
    # 研究领域
    fields = paper.get('fieldsOfStudy')
    if fields:
        lines.append(f"🔬 研究领域: {', '.join(fields)}")
    
    # S2 研究领域详情
    s2_fields = paper.get('s2FieldsOfStudy')
    if s2_fields and show_full:
        categories = [f.get('category', '') for f in s2_fields if f.get('category')]
        if categories:
            lines.append(f"   S2领域: {', '.join(set(categories))}")
    
    # 出版类型
    pub_types = paper.get('publicationTypes')
    if pub_types and show_full:
        lines.append(f"📑 出版类型: {', '.join(pub_types)}")
    
    # TLDR (AI 摘要)
    tldr = paper.get('tldr')
    if tldr:
        tldr_text = tldr.get('text', '')
        if tldr_text:
            lines.append(f"💡 TLDR: {tldr_text}")
    
    # 摘要
    abstract = paper.get('abstract')
    if abstract:
        if show_full:
            lines.append(f"📝 摘要: {abstract}")
        else:
            short_abstract = abstract[:200] + "..." if len(abstract) > 200 else abstract
            lines.append(f"📝 摘要: {short_abstract}")
    
    # 开放获取
    is_open = paper.get('isOpenAccess')
    if is_open is not None and show_full:
        lines.append(f"🔓 开放获取: {'是' if is_open else '否'}")
    
    pdf = paper.get('openAccessPdf')
    if pdf and pdf.get('url'):
        lines.append(f"📥 PDF: {pdf['url']}")
    
    # 嵌入向量
    embedding = paper.get('embedding')
    if embedding and show_full:
        model = embedding.get('model', 'unknown')
        vector = embedding.get('vector', [])
        lines.append(f"🧮 Embedding: {model} ({len(vector)} 维)")
    
    return "\n".join(lines)


if __name__ == "__main__":
    # 测试客户端
    client = SemanticScholarClient()
    
    print("=" * 60)
    print("Semantic Scholar API 客户端测试")
    print("=" * 60)
    
    # 测试关键词搜索
    print("\n🔍 测试关键词搜索: 'machine learning'")
    results = client.search_papers("machine learning", limit=3)
    print(f"找到 {results.get('total', 0)} 篇论文，显示前 {len(results.get('data', []))} 篇:\n")
    
    for paper in results.get('data', []):
        print(format_paper(paper))
        print("-" * 40)
