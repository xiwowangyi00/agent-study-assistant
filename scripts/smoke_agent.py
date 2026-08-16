"""阶段 2 验收：Agent 引擎真机冒烟（需服务已启动 + .env 已配 Key）。

用法：
  python scripts/smoke_agent.py "计算 6*7"     # 工具调用
  python scripts/smoke_agent.py "帮我总结课件"  # 模块路由
"""
import json
import sys

import httpx

BASE = "http://127.0.0.1:8000"


def _escape(text: str) -> str:
    """转义非 ASCII，避免控制台编码干扰验证。"""
    return text.encode("unicode_escape").decode()


def main() -> int:
    prompt = sys.argv[1] if len(sys.argv) > 1 else "计算 6*7"
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as client:
        # 记忆 API 冒烟
        client.put("/api/profile", json={"school": "测试大学", "major": "计算机", "grade": "大二"})
        profile = client.get("/api/profile").json()
        print("[profile]", _escape(json.dumps(profile, ensure_ascii=False)))
        client.post("/api/courses", json={"name": "数据结构", "term": "2026秋"})
        print("[courses]", len(client.get("/api/courses").json()))
        print("[modules]", [m["id"] for m in client.get("/api/modules").json()])

        sid = client.post("/api/sessions").json()["id"]
        print(f"\n[session] {sid}  prompt: {_escape(prompt)}")
        with client.stream(
            "POST", f"/api/sessions/{sid}/messages", json={"content": prompt}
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
                    print(f"[tool_result] {ev['tool']} -> {_escape(ev['summary'][:120])}")
                elif t == "delta":
                    print(_escape(ev["content"]), end="")
                elif t == "message":
                    print("\n[done]")
                elif t == "error":
                    print(f"\n[error] {_escape(ev['detail'])}")
                    return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
