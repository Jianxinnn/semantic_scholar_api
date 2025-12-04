"""
Semantic Scholar 统一查询工具
整合了关键词、标题、DOI、作者、期刊、日期等多种查询功能。
"""
import argparse
import sys
from datetime import datetime, timedelta
from typing import List, Optional
from semantic_scholar_client import SemanticScholarClient, format_paper

# ==========================================
# 功能实现函数
# ==========================================

def cmd_keyword(args):
    """处理关键词搜索"""
    client = SemanticScholarClient()
    query = " ".join(args.keywords)
    
    print(f"\n🔍 正在搜索关键词: {query}")
    if args.year: print(f"   年份: {args.year}")
    if args.fields: print(f"   研究领域: {', '.join(args.fields)}")
    if args.open_access: print("   仅开放获取: 是")
    print("=" * 60)
    
    try:
        results = client.search_by_keywords(
            keywords=args.keywords,
            limit=args.limit,
            offset=args.offset,
            year=args.year,
            fields_of_study=args.fields,
            open_access_pdf=args.open_access,
            min_citation_count=args.citations,
            publication_types=args.pub_types
        )
        _print_search_results(results, args.offset)
    except Exception as e:
        print(f"❌ 搜索失败: {e}")

def cmd_title(args):
    """处理标题搜索"""
    client = SemanticScholarClient()
    search_title = f'"{args.title}"' if args.exact else args.title
    
    print(f"\n🔍 正在搜索标题: {args.title}")
    if args.exact: print("   模式: 精确匹配")
    print("=" * 60)
    
    try:
        results = client.search_by_title(
            title=search_title,
            limit=args.limit,
            year=args.year,
            fields_of_study=args.fields
        )
        _print_search_results(results, 0)
    except Exception as e:
        print(f"❌ 搜索失败: {e}")

def cmd_doi(args):
    """处理 DOI 查询"""
    client = SemanticScholarClient()
    print(f"\n🔍 正在查询 DOI: {args.doi}")
    print("=" * 60)
    
    try:
        paper = client.get_paper_by_doi(args.doi)
        print(format_paper(paper, show_full=True))
        
        if args.citations:
            _print_related_papers(client, paper.get('paperId'), 'citations', "📚 引用该论文的论文")
        
        if args.references:
            _print_related_papers(client, paper.get('paperId'), 'references', "📖 该论文的参考文献")
            
    except Exception as e:
        print(f"❌ 查询失败: {e}")

def cmd_journal(args):
    """处理期刊搜索"""
    client = SemanticScholarClient()
    print(f"\n🔍 正在搜索期刊: {args.journal}")
    if args.query: print(f"   关键词: {args.query}")
    print("=" * 60)
    
    try:
        results = client.search_by_journal(
            journal_name=args.journal,
            query=args.query,
            limit=args.limit,
            year=args.year,
            min_citation_count=args.citations
        )
        _print_search_results(results, 0)
    except Exception as e:
        print(f"❌ 搜索失败: {e}")

def cmd_author(args):
    """处理作者搜索"""
    client = SemanticScholarClient()
    
    if args.subcommand == 'search':
        print(f"\n🔍 正在搜索作者: {args.name}")
        print("=" * 60)
        try:
            results = client.search_authors(args.name, limit=args.limit)
            _print_author_results(results)
        except Exception as e:
            print(f"❌ 搜索失败: {e}")
            
    elif args.subcommand == 'papers':
        print(f"\n🔍 正在获取作者论文，作者ID: {args.author_id}")
        print("=" * 60)
        try:
            # 获取基本信息
            author = client.get_author(args.author_id)
            print(f"\n👤 作者: {author.get('name', 'N/A')}")
            print(f"📄 论文总数: {author.get('paperCount', 'N/A')}")
            print("-" * 40)
            
            # 获取论文
            fields = ["paperId", "title", "year", "citationCount", "venue", "externalIds"]
            params = {"fields": ",".join(fields), "limit": args.limit}
            response = client._make_request("GET", f"/author/{args.author_id}/papers", params=params)
            
            print(f"\n📚 论文列表（显示前 {len(response.get('data', []))} 篇）:\n")
            for i, paper in enumerate(response.get('data', []), 1):
                print(f"[{i}] {paper.get('title', 'N/A')}")
                print(f"    年份: {paper.get('year', 'N/A')} | 引用: {paper.get('citationCount', 'N/A')}")
                if paper.get('venue'): print(f"    发表: {paper.get('venue')}")
                print("-" * 40)
        except Exception as e:
            print(f"❌ 获取失败: {e}")

def cmd_date(args):
    """处理日期/最近搜索"""
    client = SemanticScholarClient()
    
    # 处理最近 N 天的特殊逻辑
    if args.days or args.today or args.yesterday or args.date:
        _search_recent_logic(args, client)
        return

    # 普通年份范围搜索
    print(f"\n🔍 正在搜索: {args.query}")
    range_str = f"{args.start or ''}-{args.end or ''}"
    print(f"   年份范围: {range_str}")
    print("=" * 60)
    
    try:
        results = client.search_by_date(
            query=args.query,
            start_year=args.start,
            end_year=args.end,
            limit=args.limit,
            offset=args.offset,
            fields_of_study=args.fields
        )
        _print_search_results(results, args.offset)
    except Exception as e:
        print(f"❌ 搜索失败: {e}")

def cmd_details(args):
    """获取论文详细信息"""
    client = SemanticScholarClient()
    print(f"\n🔍 正在获取论文: {args.paper_id}")
    print("=" * 60)
    
    try:
        if args.tldr:
            paper = client.get_paper_with_tldr(args.paper_id)
        elif args.full or args.all:
            paper = client.get_paper_full_details(args.paper_id)
        else:
            paper = client.get_paper_by_id(args.paper_id)
            
        print("\n📋 论文详情:\n")
        print(format_paper(paper, show_full=(args.full or args.all)))
        
        if args.bibtex or args.all:
            print("\n=== BibTeX ===")
            print(client.get_paper_bibtex(args.paper_id) or "N/A")
            
        if args.embedding or args.all:
            print("\n=== Embedding ===")
            emb = client.get_paper_with_embedding(args.paper_id).get('embedding', {})
            if emb:
                print(f"Model: {emb.get('model')}, Dim: {len(emb.get('vector', []))}")
                
        if args.recommendations or args.all:
            _print_related_papers(client, paper.get('paperId'), 'recommendations', "💡 推荐的相关论文", limit=5)
            
    except Exception as e:
        print(f"❌ 获取失败: {e}")

# ==========================================
# 辅助函数
# ==========================================

def _print_search_results(results, offset):
    """打印搜索结果列表"""
    total = results.get('total', 0)
    papers = results.get('data', [])
    
    start_num = offset + 1
    end_num = offset + len(papers)
    print(f"\n📊 找到 {total} 篇论文，显示第 {start_num}-{end_num} 篇:\n")
    
    for i, paper in enumerate(papers, start_num):
        print(f"[{i}]")
        print(format_paper(paper))
        print("-" * 40)
    
    if total > end_num:
        print(f"\n💡 还有 {total - end_num} 篇论文未显示，使用 --offset {end_num} 查看更多")

def _print_author_results(results):
    """打印作者搜索结果"""
    authors = results.get('data', [])
    print(f"\n📊 找到 {results.get('total', 0)} 位作者:\n")
    for i, author in enumerate(authors, 1):
        print(f"[{i}] {author.get('name')} (ID: {author.get('authorId')})")
        print(f"    机构: {', '.join(author.get('affiliations', []))}")
        print(f"    论文: {author.get('paperCount')} | 引用: {author.get('citationCount')} | H-Index: {author.get('hIndex')}")
        print("-" * 40)

def _print_related_papers(client, paper_id, type_key, title, limit=5):
    """打印相关论文（引用/参考文献/推荐）"""
    if not paper_id: return
    print(f"\n{title}:")
    print("-" * 40)
    
    if type_key == 'citations':
        res = client.get_paper_citations(paper_id, limit=limit)
        papers = [item.get('citingPaper') for item in res.get('data', [])]
    elif type_key == 'references':
        res = client.get_paper_references(paper_id, limit=limit)
        papers = [item.get('citedPaper') for item in res.get('data', [])]
    elif type_key == 'recommendations':
        res = client.get_recommended_papers(paper_id, limit=limit)
        papers = res.get('recommendedPapers', [])
    else:
        papers = []
        
    for i, p in enumerate(papers, 1):
        if p:
            print(f"[{i}] {p.get('title', 'N/A')} ({p.get('year', 'N/A')})")

def _search_recent_logic(args, client):
    """处理最近日期搜索的特殊逻辑"""
    # 确定日期范围
    today = datetime.now().date()
    target_date_start = None
    target_date_end = today

    if args.date:
        try:
            target_date = datetime.strptime(args.date, "%Y-%m-%d").date()
            target_date_start = target_date
            target_date_end = target_date
        except ValueError:
            print("❌ 日期格式错误，应为 YYYY-MM-DD")
            return
    elif args.today:
        target_date_start = today
    elif args.yesterday:
        target_date_start = today - timedelta(days=1)
        target_date_end = target_date_start
    else: # days
        target_date_start = today - timedelta(days=args.days - 1)
    
    print(f"\n🔍 正在搜索: {args.query}")
    print(f"   日期范围: {target_date_start} 至 {target_date_end}")
    print("=" * 60)
    
    # API 限制只能按年搜索，所以我们搜索当年，然后客户端过滤
    search_year = str(target_date_start.year)
    
    all_papers = []
    offset = 0
    limit = args.limit
    search_limit = min(limit * 10, 100)
    
    # 循环搜索并过滤
    for _ in range(10): # 最多尝试10页
        results = client.search_papers(
            query=args.query,
            limit=search_limit,
            offset=offset,
            year=search_year,
            fields_of_study=args.fields
        )
        
        papers = results.get('data', [])
        if not papers: break
        
        for paper in papers:
            pub_date_str = paper.get('publicationDate')
            if pub_date_str:
                try:
                    p_date = datetime.strptime(pub_date_str, "%Y-%m-%d").date()
                    if target_date_start <= p_date <= target_date_end:
                        all_papers.append(paper)
                except ValueError:
                    continue
        
        if len(all_papers) >= limit: break
        offset += search_limit
        if len(papers) < search_limit: break # 没有更多了
    
    # 结果展示
    final_papers = all_papers[:limit]
    print(f"\n📊 找到 {len(final_papers)} 篇论文:\n")
    for i, paper in enumerate(final_papers, 1):
        print(f"[{i}]")
        print(format_paper(paper))
        print(f"📆 发表日期: {paper.get('publicationDate')}")
        print("-" * 40)

# ==========================================
# 主函数 & 参数解析
# ==========================================

def main():
    parser = argparse.ArgumentParser(description="Semantic Scholar 学术文献查询全能工具")
    subparsers = parser.add_subparsers(dest="command", help="可用命令", required=True)

    # 1. 关键词搜索 (keyword)
    p_kw = subparsers.add_parser("keyword", help="通过关键词搜索")
    p_kw.add_argument("keywords", nargs="+", help="搜索关键词")
    p_kw.add_argument("-l", "--limit", type=int, default=10)
    p_kw.add_argument("--offset", type=int, default=0)
    p_kw.add_argument("-y", "--year", help="年份 (e.g., 2023, 2020-2024)")
    p_kw.add_argument("-f", "--fields", action="append", help="研究领域")
    p_kw.add_argument("-o", "--open-access", action="store_true")
    p_kw.add_argument("-c", "--citations", type=int, help="最小引用数")
    p_kw.add_argument("-t", "--pub-types", action="append", help="出版类型")
    p_kw.set_defaults(func=cmd_keyword)

    # 2. 标题搜索 (title)
    p_title = subparsers.add_parser("title", help="通过标题搜索")
    p_title.add_argument("title", help="论文标题")
    p_title.add_argument("-x", "--exact", action="store_true", help="精确匹配")
    p_title.add_argument("-l", "--limit", type=int, default=10)
    p_title.add_argument("-y", "--year", help="年份")
    p_title.add_argument("-f", "--fields", action="append", help="研究领域")
    p_title.set_defaults(func=cmd_title)

    # 3. DOI 查询 (doi)
    p_doi = subparsers.add_parser("doi", help="通过 DOI 查询")
    p_doi.add_argument("doi", help="论文 DOI")
    p_doi.add_argument("-c", "--citations", action="store_true", help="显示引用")
    p_doi.add_argument("-r", "--references", action="store_true", help="显示参考文献")
    p_doi.set_defaults(func=cmd_doi)

    # 4. 期刊搜索 (journal)
    p_jour = subparsers.add_parser("journal", help="在指定期刊搜索")
    p_jour.add_argument("journal", help="期刊名称")
    p_jour.add_argument("-q", "--query", default="", help="关键词")
    p_jour.add_argument("-l", "--limit", type=int, default=10)
    p_jour.add_argument("-y", "--year", help="年份")
    p_jour.add_argument("-c", "--citations", type=int, help="最小引用数")
    p_jour.set_defaults(func=cmd_journal)

    # 5. 作者功能 (author)
    p_auth = subparsers.add_parser("author", help="作者相关功能")
    auth_subs = p_auth.add_subparsers(dest="subcommand", required=True)
    
    # author search
    p_auth_s = auth_subs.add_parser("search", help="搜索作者")
    p_auth_s.add_argument("name", help="作者姓名")
    p_auth_s.add_argument("-l", "--limit", type=int, default=10)
    
    # author papers
    p_auth_p = auth_subs.add_parser("papers", help="获取作者论文")
    p_auth_p.add_argument("author_id", help="作者ID")
    p_auth_p.add_argument("-l", "--limit", type=int, default=10)
    p_auth.set_defaults(func=cmd_author)

    # 6. 日期/最近搜索 (date)
    p_date = subparsers.add_parser("date", help="按日期搜索")
    p_date.add_argument("query", help="搜索关键词")
    p_date.add_argument("-s", "--start", type=int, help="起始年份")
    p_date.add_argument("-e", "--end", type=int, help="结束年份")
    p_date.add_argument("-l", "--limit", type=int, default=10)
    p_date.add_argument("--offset", type=int, default=0)
    p_date.add_argument("-f", "--fields", action="append", help="研究领域")
    # 最近日期选项
    p_date.add_argument("-d", "--days", type=int, help="最近N天")
    p_date.add_argument("--today", action="store_true", help="今天")
    p_date.add_argument("--yesterday", action="store_true", help="昨天")
    p_date.add_argument("--date", help="指定日期 (YYYY-MM-DD)")
    p_date.set_defaults(func=cmd_date)

    # 7. 详情查询 (details)
    p_det = subparsers.add_parser("details", help="获取论文详细信息")
    p_det.add_argument("paper_id", help="论文ID (DOI, S2 ID, ArXiv等)")
    p_det.add_argument("-f", "--full", action="store_true", help="完整信息")
    p_det.add_argument("-t", "--tldr", action="store_true", help="TLDR摘要")
    p_det.add_argument("-b", "--bibtex", action="store_true", help="BibTeX")
    p_det.add_argument("-e", "--embedding", action="store_true", help="Embedding")
    p_det.add_argument("-r", "--recommendations", action="store_true", help="推荐论文")
    p_det.add_argument("-a", "--all", action="store_true", help="所有信息")
    p_det.set_defaults(func=cmd_details)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
