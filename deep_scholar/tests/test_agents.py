"""测试 Agents"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def test_searcher():
    from deep_scholar.agents.searcher import searcher
    response = searcher.run("搜索 transformer 论文，5篇")
    print(response.content if hasattr(response, 'content') else response)


def test_team():
    from deep_scholar.agents.team import deep_scholar
    response = deep_scholar.run("Transformer 最新进展")
    print(response.content if hasattr(response, 'content') else response)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", choices=["searcher", "team"], default="searcher")
    args = parser.parse_args()
    
    if args.test == "searcher":
        test_searcher()
    else:
        test_team()
