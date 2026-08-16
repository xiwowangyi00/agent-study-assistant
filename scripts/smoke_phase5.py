"""阶段 5 验收：论文与科研模块真机冒烟（需服务已启动 + .env 已配 Key）。

用法：
  python scripts/smoke_phase5.py
"""
import json

import httpx

BASE = "http://127.0.0.1:8000"


def _escape(text: str) -> str:
    return text.encode("unicode_escape").decode()


def main() -> int:
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as client:
        # 1. 上传一篇论文分类文献
        files = {"file": ("注意力机制综述.txt", "注意力机制是深度学习中重要的技术，广泛应用于自然语言处理与推荐系统。", "text/plain")}
        doc = client.post("/api/documents", files=files, data={"category": "thesis"}).json()
        print("[upload]", _escape(json.dumps(doc, ensure_ascii=False)))

        # 2. 论文项目 API
        p = client.post("/api/thesis-projects", json={
            "title": "基于注意力机制的推荐系统", "direction": "推荐系统", "stage": "开题", "deadline": "2026-12-01",
        }).json()
        print("[thesis project]", _escape(json.dumps(p, ensure_ascii=False)))

        # 3. 对话：论文模块 + 引用工具 + 项目保存
        sid = client.post("/api/sessions").json()["id"]
        prompts = [
            "论文开题怎么写？我方向是推荐系统",
            "帮我生成这条文献的引用：作者 San Zhang，2024 年，题目 Attention in Recommender Systems，发表于 Journal of AI 第 12 卷 3 期 45-60 页",
            "我的论文《基于注意力机制的推荐系统》进入写作阶段了",
        ]
        for prompt in prompts:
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
                        print(f"[tool_result] {ev['tool']} -> {_escape(ev['summary'][:180])}")
                    elif t == "delta":
                        print(_escape(ev["content"]), end="")
                    elif t == "message":
                        print("\n[done]")
                    elif t == "error":
                        print(f"\n[error] {_escape(ev['detail'])}")
                        return 1

        # 4. 检查论文项目是否被工具更新
        projects = client.get("/api/thesis-projects").json()
        print("\n[projects now]", _escape(json.dumps(projects, ensure_ascii=False)))

        # 5. 清理
        for pr in projects:
            client.delete(f"/api/thesis-projects/{pr['id']}")
        client.delete(f"/api/documents/{doc['id']}")
        print("[cleanup] done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
