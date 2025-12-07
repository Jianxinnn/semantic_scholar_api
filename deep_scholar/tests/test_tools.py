"""测试 Semantic Scholar Tools"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from deep_scholar.tools.scholar import search_papers, get_paper, get_citations


def test_search():
    result = search_papers("machine learning", limit=5)
    print(result)
    assert "检索" in result


def test_paper():
    result = get_paper("204e3073870fae3d05bcbc2f6a8e263d9b72e776")
    print(result)
    assert "Attention" in result or "论文" in result


def test_citations():
    result = get_citations("204e3073870fae3d05bcbc2f6a8e263d9b72e776", limit=5)
    print(result)
    assert "引用" in result


if __name__ == "__main__":
    test_search()
    test_paper()
    test_citations()
    print("\n✅ 测试通过")
