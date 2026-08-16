"""阶段 3 验收：上传课件 → 知识库检索 → 课程模块对话（需服务已启动 + .env 已配 Key）。

用法：
  python scripts/smoke_phase3.py
"""
import json
import sys

import httpx

BASE = "http://127.0.0.1:8000"

SAMPLE_TEXT = """数据结构是计算机专业核心课程，主要研究数据的组织、存储与处理方式。

栈是一种后进先出（LIFO）的线性结构，只能在一端进行插入和删除操作。
队列是一种先进先出（FIFO）的线性结构，在一端插入，在另一端删除。

二叉树是每个节点最多有两个子节点的树形结构，常用于搜索与排序。
二叉搜索树的左子树所有节点值小于根节点，右子树所有节点值大于根节点。

时间复杂度描述算法运行时间随输入规模增长的趋势。
大 O 表示法用于描述算法复杂度的上界，例如 O(n)、O(log n)。
"""


def _escape(text: str) -> str:
    return text.encode("unicode_escape").decode()


def main() -> int:
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as client:
        # 1. 上传课件
        files = {"file": ("数据结构课件.txt", SAMPLE_TEXT.encode("utf-8"), "text/plain")}
        resp = client.post("/api/documents", files=files)
        doc = resp.json()
        print("[upload]", _escape(json.dumps(doc, ensure_ascii=False)))
        docs = client.get("/api/documents").json()
        print("[doc count]", len(docs))

        # 2. 对话：课程模块 + knowledge_search
        sid = client.post("/api/sessions").json()["id"]
        print(f"\n[session] {sid}  prompt: 帮我总结课件中二叉树的内容")
        with client.stream(
            "POST",
            f"/api/sessions/{sid}/messages",
            json={"content": "帮我总结课件中二叉树的内容"},
        ) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line.startswith("data: "):
                    continue
                ev = json.loads(line[6:])
                t = ev["type"]
                if t == "module":
                    print(f"[module] {ev['module']}")
                elif t == "tool_start":
                    print(f"[tool_start] {ev['tool']} {ev['arguments']}")
                elif t == "tool_result":
                    print(f"[tool_result] {ev['tool']} -> {_escape(ev['summary'][:150])}")
                elif t == "delta":
                    print(_escape(ev["content"]), end="")
                elif t == "message":
                    print("\n[done]")
                elif t == "error":
                    print(f"\n[error] {_escape(ev['detail'])}")
                    return 1

        # 3. 清理：删除测试文档
        client.delete(f"/api/documents/{doc['id']}")
        print("[cleanup] doc deleted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
