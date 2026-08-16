"""阶段 1 验收：多轮对话记忆验证（需服务已启动 + .env 已配 Key）。

用法：
  python scripts/smoke_multiturn.py
"""
import json

import httpx

BASE = "http://127.0.0.1:8000"

QUESTIONS = [
    "帮我总结一下这门课的核心概念",
    "我刚才让你做什么？",  # 验证上下文记忆
]


def _escape(text: str) -> str:
    """转义非 ASCII，避免控制台编码干扰验证。"""
    return text.encode("unicode_escape").decode()


def main() -> int:
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as client:
        sid = client.post("/api/sessions").json()["id"]
        print(f"[session] {sid}")
        for q in QUESTIONS:
            with client.stream(
                "POST", f"/api/sessions/{sid}/messages", json={"content": q}
            ) as resp:
                resp.raise_for_status()
                events = [
                    json.loads(line[6:])
                    for line in resp.iter_lines()
                    if line.startswith("data: ")
                ]
                finals = [e for e in events if e["type"] == "message"]
                errors = [e for e in events if e["type"] == "error"]
                print(f"\n[Q] {_escape(q)}")
                if finals:
                    print(f"[A] {_escape(finals[0]['content'])}")
                if errors:
                    print(f"[error] {_escape(errors[0]['detail'])}")
                    return 1
        detail = client.get(f"/api/sessions/{sid}").json()
        print(f"\n[messages stored] {len(detail['messages'])}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
