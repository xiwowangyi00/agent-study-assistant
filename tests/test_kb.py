"""知识库（jieba + BM25 × TF-IDF 混合检索）单元测试。"""
from app.rag.chunker import chunk_text
from app.rag.kb import KnowledgeBase
from app.store.db import init_db


def _make_kb(tmp_path) -> KnowledgeBase:
    db = tmp_path / "test.db"
    init_db(db)
    return KnowledgeBase(db_path=db)


def test_add_and_list_document(tmp_path):
    kb = _make_kb(tmp_path)
    assert kb.list_documents() == []

    doc = kb.add_document("数据结构课件.txt", "数据结构是计算机专业核心课程，研究数据的组织与存储。")
    assert doc["name"] == "数据结构课件.txt"
    assert doc["char_count"] > 0
    assert doc["chunk_count"] >= 1

    docs = kb.list_documents()
    assert len(docs) == 1
    assert docs[0]["status"] == "ready"


def test_search_recalls_keyword(tmp_path):
    kb = _make_kb(tmp_path)
    kb.add_document(
        "数据结构.txt",
        "数据结构是计算机专业核心课程，主要研究数据的组织、存储与处理方式。",
    )

    results = kb.search("数据结构")
    assert results
    assert results[0]["doc_name"] == "数据结构.txt"
    assert "数据结构" in results[0]["chunk_text"]
    assert results[0]["score"] > 0


def test_delete_removes_from_search(tmp_path):
    kb = _make_kb(tmp_path)
    doc = kb.add_document("线性代数.txt", "线性代数是研究向量、矩阵与线性变换的数学分支。")

    assert kb.search("矩阵")
    assert kb.delete_document(doc["id"]) is True
    assert kb.search("矩阵") == []
    assert kb.delete_document(doc["id"]) is False


def test_empty_kb_search_returns_empty(tmp_path):
    kb = _make_kb(tmp_path)
    assert kb.search("数据结构") == []


def test_category_filter(tmp_path):
    kb = _make_kb(tmp_path)
    kb.add_document("数据结构课件.txt", "数据结构是计算机核心课程。", category="course")
    kb.add_document("论文.txt", "注意力机制在推荐系统中的应用。", category="thesis")

    assert kb.search("注意力") and kb.search("注意力")[0]["category"] == "thesis"
    assert kb.search("注意力", category="course") == []
    assert kb.search("注意力", category="thesis")[0]["doc_name"] == "论文.txt"
    # 默认 category 为 course
    docs = kb.list_documents()
    by_name = {d["name"]: d["category"] for d in docs}
    assert by_name["数据结构课件.txt"] == "course"
    assert by_name["论文.txt"] == "thesis"


def test_chunker_tracks_sections():
    text = (
        "# 第一章 引言\n这是引言内容。\n\n"
        "# 第二章 方法\n这是方法内容，介绍具体算法。\n\n"
        "## 2.1 细节\n深入细节。"
    )
    chunks = chunk_text(text)
    assert chunks[0]["section"] == "第一章 引言"
    assert "方法" in chunks[1]["section"]
    assert chunks[-1]["section"] == "2.1 细节"


def test_search_returns_section(tmp_path):
    kb = _make_kb(tmp_path)
    kb.add_document("课件.md", "# 二叉树\n二叉树每个节点最多两个子节点。")
    hits = kb.search("二叉树")
    assert hits and hits[0]["section"] == "二叉树"
    assert hits[0]["doc_name"] == "课件.md"


def test_content_hash_dedup(tmp_path):
    kb = _make_kb(tmp_path)
    text = "栈是后进先出的线性结构。"
    first = kb.add_document("栈.txt", text)
    assert first["deduplicated"] is False
    second = kb.add_document("栈（副本）.txt", text)
    assert second["deduplicated"] is True
    assert second["id"] == first["id"]
    assert len(kb.list_documents()) == 1


def test_hybrid_ranking_prefers_relevant(tmp_path):
    kb = _make_kb(tmp_path)
    kb.add_document("数学.txt", "极限与洛必达法则用于求解未定式。")
    kb.add_document("概率.txt", "随机变量与分布函数描述随机现象。")
    hits = kb.search("洛必达法则 极限")
    assert hits and hits[0]["doc_name"] == "数学.txt"


def test_search_returns_correct_chunk_of_same_doc(tmp_path):
    """回归：同一文档多个 chunk 时，RRF 不能按 doc_id 折叠成最后一个 chunk。"""
    kb = _make_kb(tmp_path)
    kb.add_document(
        "课件.md",
        "# 第二章 栈与队列\n栈是后进先出（LIFO）的线性结构，只能在一端进行插入和删除。\n"
        "队列是先进先出（FIFO）的线性结构，在一端插入、另一端删除。\n\n"
        "# 第三章 二叉树\n二叉树每个节点最多有两个子节点，常用于搜索与排序。",
    )
    hits = kb.search("栈 队列 区别")
    assert hits
    top = hits[0]
    assert "栈" in top["chunk_text"] and "队列" in top["chunk_text"]
    assert top["section"] != "二叉树"
