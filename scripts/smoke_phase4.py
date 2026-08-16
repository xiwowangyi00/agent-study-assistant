"""阶段 4 验收：错题本 + 作业模块真机冒烟（需服务已启动 + .env 已配 Key）。

用法：
  python scripts/smoke_phase4.py
"""
import json

import httpx

BASE = "http://127.0.0.1:8000"


def _escape(text: str) -> str:
    return text.encode("unicode_escape").decode()


def main() -> int:
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as client:
        # 1. 预置两道错题
        for q in [
            {"question": "lim x->0 sinx/x 等于多少？", "subject": "高等数学", "answer": "1", "knowledge_points": ["极限"]},
            {"question": "掷一枚骰子，出现偶数点的概率？", "subject": "概率论", "answer": "1/2", "knowledge_points": ["古典概型"]},
        ]:
            r = client.post("/api/wrong-questions", json=q)
            print("[add]", r.json()["id"])

        stats = client.get("/api/wrong-questions/stats").json()
        print("[stats]", _escape(json.dumps(stats, ensure_ascii=False)))
        practice = client.get("/api/wrong-questions/practice", params={"count": 2}).json()
        print("[practice count]", len(practice))

        # 2. 作业模块对话：应路由 homework 并调用错题本工具
        sid = client.post("/api/sessions").json()["id"]
        for prompt in [
            "这道题怎么做：lim x->0 sinx/x 等于多少？",
            "帮我看看错题本里极限相关的题，我想复习",
        ]:
            print(f"\n[prompt] {_escape(prompt)}")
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
                        print(f"[tool_result] {ev['tool']} -> {_escape(ev['summary'][:140])}")
                    elif t == "delta":
                        print(_escape(ev["content"]), end="")
                    elif t == "message":
                        print("\n[done]")
                    elif t == "error":
                        print(f"\n[error] {_escape(ev['detail'])}")
                        return 1

        # 3. 清理测试错题
        for w in client.get("/api/wrong-questions").json():
            client.delete(f"/api/wrong-questions/{w['id']}")
        print("\n[cleanup] wrong questions cleared")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
