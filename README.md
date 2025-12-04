# Semantic Scholar 文献查询工具

基于 Semantic Scholar API 的学术文献查询工具集，已整合为单一入口，支持多种高级查询。

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置

确保 `.env` 文件中包含 API 密钥：

```
Semantic_Search_API_KEY=你的API密钥
```

## 统一入口 `scholar.py` 使用方法

所有功能均通过 `scholar.py` 访问，使用子命令区分不同功能。

### 1. 关键词搜索 (keyword)

```bash
# 基本搜索
python scholar.py keyword "machine learning"

# 高级过滤
python scholar.py keyword "deep learning" \
  -y 2023-2024 \
  -f "Computer Science" \
  -o \
  -c 50 \
  -l 20
```

### 2. 标题搜索 (title)

```bash
# 模糊搜索
python scholar.py title "Attention is All You Need"

# 精确匹配
python scholar.py title "Attention is All You Need" -x
```

### 3. DOI 查询 (doi)

```bash
# 查询 DOI 并显示引用和参考文献
python scholar.py doi "10.1038/s41586-021-03819-2" -c -r
```

### 4. 期刊搜索 (journal)

```bash
# 在 Nature 中搜索 AI 相关论文
python scholar.py journal "Nature" -q "artificial intelligence" -y 2024
```

### 5. 作者搜索 (author)

```bash
# 搜索作者
python scholar.py author search "Yann LeCun"

# 获取作者论文
python scholar.py author papers "1741101" -l 20
```

### 6. 日期/最近搜索 (date)

```bash
# 按年份范围搜索
python scholar.py date "transformer" -s 2020 -e 2024

# 搜索今天的论文
python scholar.py date "LLM" --today

# 搜索最近 7 天的论文
python scholar.py date "diffusion models" -d 7

# 搜索指定日期的论文
python scholar.py date "AI" --date 2025-01-01
```

### 7. 获取论文详情 (details)

```bash
# 获取完整信息（含 TLDR、BibTeX、Embedding、推荐）
python scholar.py details "DOI:10.1038/xxx" --all

# 仅获取 BibTeX
python scholar.py details "DOI:10.1038/xxx" --bibtex
```

## 项目结构

| 文件 | 说明 |
|------|------|
| `scholar.py` | **统一入口工具**，包含所有 CLI 功能 |
| `semantic_scholar_client.py` | **核心客户端库**，封装 API 调用逻辑 |
| `requirements.txt` | 依赖列表 |
| `.env` | 环境变量配置 |

## API 速率限制

客户端已内置速率限制（1次/秒），所有 API 调用会自动排队，避免触发 429 错误。
