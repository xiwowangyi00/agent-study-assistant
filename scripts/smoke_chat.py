"""阶段 1 真机冒烟脚本：走真实 HTTP 接口与 DeepSeek 对话。

前置条件：
  1. 服务已启动：  python -m app.main
  2. .env 已配置 DEEPSEEK_API_KEY

用法：
  python scripts/smoke_chat.py "你好，请用一句话介绍自己"
"""
import json
import sys

import httpx

BASE = "http://127.0.0.1:8000"


def main() -> int:
    prompt = sys.argv[1] if len(sys.argv) > 1 else "你好，请用一句话介绍你自己"
    with httpx.Client(base_url=BASE, timeout=120, trust_env=False) as client:
        sid = client.post("/api/sessions").json()["id"]
        print(f"[session] {sid}")

        with client.stream(
            "POST", f"/api/sessions/{sid}/messages", json={"content": prompt}
        ) as resp:
            resp.raise_for_status()
            print(f"[status] {resp.status_code} {resp.headers.get('content-type')}")
            got_error = False
            for line in resp.iter_lines():
                if not line.startswith("data: "):
                    continue
                event = json.loads(line[6:])
                if event["type"] == "delta":
                    print(event["content"], end="", flush=True)
                elif event["type"] == "message":
                    print("\n[done]")
                elif event["type"] == "error":
                    print(f"\n[error] {event['detail']}")
                    got_error = True
            return 1 if got_error else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
