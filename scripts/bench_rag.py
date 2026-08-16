"""RAG 性能基准（阶段 8）：大文档切分/索引耗时 + 检索延迟。

使用临时库（data/bench_rag.db），跑完自动清理；不调用真实 API。
用法：
  python scripts/bench_rag.py
"""
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.rag.chunker import chunk_text
from app.rag.kb import KnowledgeBase
from app.store.db import init_db

DB = Path("data/bench_rag.db")


def main() -> None:
    if DB.exists():
        DB.unlink()
    init_db(DB)
    kb = KnowledgeBase(DB)
    kb.load_from_db()

    # 大文档：约 2000 段 × ~55 字符 ≈ 110KB 中文
    paras = [
        f"第{i}章：数据结构与算法{i}，讨论栈队列二叉树哈希表排序搜索，"
        f"以及时间复杂度 O(log n) 与空间优化策略{i}。"
        for i in range(2000)
    ]
    text = "\n\n".join(paras)
    print(f"文档大小: {len(text):,} 字符")

    t0 = time.perf_counter()
    chunks = chunk_text(text)
    t1 = time.perf_counter()
    print(f"切分: {len(chunks)} 块, 耗时 {t1 - t0:.3f}s")

    t0 = time.perf_counter()
    doc = kb.add_document("bench.txt", text)
    t1 = time.perf_counter()
    print(f"入库+索引: 耗时 {t1 - t0:.3f}s, chunk_count={doc['chunk_count']}")

    queries = ["二叉树", "哈希表", "时间复杂度", "栈 队列", "排序 搜索", "空间优化", "数据结构", "第1500章", "递归", "图论"]
    latencies: list[float] = []
    for _ in range(100):
        q = random.choice(queries)
        t0 = time.perf_counter()
        kb.search(q, top_k=5)
        latencies.append((time.perf_counter() - t0) * 1000)
    print(
        f"检索 100 次: 平均 {statistics.mean(latencies):.2f}ms, "
        f"中位 {statistics.median(latencies):.2f}ms, 最大 {max(latencies):.2f}ms"
    )

    DB.unlink(missing_ok=True)
    print("done（临时库已清理）")


if __name__ == "__main__":
    main()
