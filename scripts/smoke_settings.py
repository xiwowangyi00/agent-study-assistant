"""设置功能验收：服务商切换 / 语言 / 权限 / 主题 真机冒烟（需服务已启动 + .env 已配 Key）。

用法：
  python scripts/smoke_settings.py
"""
import json

import httpx

BASE = "http://127.0.0.1:8000"


def _escape(text: str) -> str:
    return text.encode("unicode_escape").decode()


def main() -> int:
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as client:
        # 1. 读取初始设置
        s = client.get("/api/settings").json()
        print("[initial]", _escape(json.dumps(s, ensure_ascii=False)))

        # 2. 更新语言/主题/权限
        r = client.put("/api/settings", json={
            "language": "en",
            "theme": "green",
            "permissions": {"web_search": False, "file_access": False},
        })
        print("[update lang/theme/perm]", r.status_code)
        s2 = r.json()
        print("[now]", _escape(json.dumps({"language": s2["language"], "theme": s2["theme"], "permissions": s2["permissions"]})))

        # 3. 英文回复验证（语言指令生效）
        sid = client.post("/api/sessions").json()["id"]
        print("\n[prompt] Introduce yourself in one line")
        with client.stream("POST", f"/api/sessions/{sid}/messages", json={"content": "Introduce yourself in one line"}) as resp:
            resp.raise_for_status()
            acc = ""
            for line in resp.iter_lines():
                if line.startswith("data: "):
                    ev = json.loads(line[6:])
                    if ev["type"] == "delta":
                        acc += ev["content"]
                    elif ev["type"] == "error":
                        print(f"[error] {_escape(ev['detail'])}")
                        return 1
            print("[reply]", _escape(acc[:200]))

        # 4. 文件工具应被权限禁用
        sid2 = client.post("/api/sessions").json()["id"]
        print("\n[prompt] list workspace files")
        with client.stream("POST", f"/api/sessions/{sid2}/messages", json={"content": "list workspace files"}) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if line.startswith("data: "):
                    ev = json.loads(line[6:])
                    if ev["type"] == "tool_result":
                        print("[tool_result]", _escape(ev["summary"][:120]))
                    elif ev["type"] == "error":
                        print(f"[error] {_escape(ev['detail'])}")
                        return 1

        # 5. 恢复默认（zh/blue/deepseek + 权限放行），避免遗留测试状态
        client.put("/api/settings", json={
            "language": "zh", "theme": "blue",
            "permissions": {"web_search": True, "file_access": True, "knowledge_search": True, "upload": True},
            "provider": {"name": "deepseek", "base_url": "", "api_key": "", "chat_model": "", "reasoner_model": ""},
        })
        s3 = client.get("/api/settings").json()
        print("\n[restored]", _escape(json.dumps({"language": s3["language"], "theme": s3["theme"], "provider": s3["provider"]["name"]})))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
