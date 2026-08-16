"""阶段 6 验收：混合检索 + 章节引用 + 去重 真机冒烟（需服务已启动 + .env 已配 Key）。

用法：
  python scripts/smoke_phase6.py
"""
import json

import httpx

BASE = "http://127.0.0.1:8000"

COURSE_MD = """# 第一章 数据结构概述
数据结构是计算机专业核心课程，研究数据的组织、存储与处理方式。

# 第二章 栈与队列
栈是后进先出（LIFO）的线性结构，只能在一端进行插入和删除。
队列是先进先出（FIFO）的线性结构，在一端插入、另一端删除。

# 第三章 二叉树
二叉树每个节点最多有两个子节点，常用于搜索与排序。
二叉搜索树的左子树所有节点值小于根节点，右子树所有节点值大于根节点。
"""


def _escape(text: str) -> str:
    return text.encode("unicode_escape").decode()


def main() -> int:
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as client:
        # 1. 上传（带章节的 Markdown 课件）
        files = {"file": ("数据结构课件.md", COURSE_MD.encode("utf-8"), "text/markdown")}
        doc1 = client.post("/api/documents", files=files, data={"category": "course"}).json()
        print("[upload1]", _escape(json.dumps(doc1, ensure_ascii=False)))

        # 2. 重复上传 → 去重
        doc2 = client.post("/api/documents", files=files, data={"category": "course"}).json()
        print("[upload2 (dup)]", _escape(json.dumps(doc2, ensure_ascii=False)))
        print("[doc count]", len(client.get("/api/documents").json()))

        # 3. 对话：应触发 knowledge_search 并带章节引用
        sid = client.post("/api/sessions").json()["id"]
        prompt = "帮我总结课件里栈和队列的区别"
        print(f"\n[prompt] {_escape(prompt)}")
        with client.stream("POST", f"/api/sessions/{sid}/messages", json={"content": prompt}) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line.startswith("data: "):
                    continue
                ev = json.loads(line[6:])
                t = ev["type"]
                if t == "module":
                    print(f"[module] {ev['module']}")
                elif t == "tool_start":
                    print(f"[tool_start] {ev['tool']} {_escape(ev['arguments'][:120])}")
                elif t == "tool_result":
                    print(f"[tool_result] {ev['tool']} -> {_escape(ev['summary'][:260])}")
                elif t == "delta":
                    print(_escape(ev["content"]), end="")
                elif t == "message":
                    print("\n[done]")
                elif t == "error":
                    print(f"\n[error] {_escape(ev['detail'])}")
                    return 1

        # 4. 清理
        client.delete(f"/api/documents/{doc1['id']}")
        print("[cleanup] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
