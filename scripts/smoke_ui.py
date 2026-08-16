"""UI 优化验收：上下文计量 + 服务商预设 真机冒烟（需服务已启动）。

用法：
  python scripts/smoke_ui.py
"""
import json

import httpx

BASE = "http://127.0.0.1:8000"


def _escape(text: str) -> str:
    return text.encode("unicode_escape").decode()


def main() -> int:
    with httpx.Client(base_url=BASE, timeout=120, trust_env=False) as client:
        # 1. 上下文计量
        sid = client.post("/api/sessions").json()["id"]
        ctx = client.get(f"/api/sessions/{sid}/context").json()
        print("[context]", _escape(json.dumps(ctx)))

        # 2. 服务商预设：保存 → 列表 → 一键激活 → 删除
        r = client.post("/api/settings/presets", json={
            "name": "测试预设", "kind": "custom",
            "base_url": "http://localhost:11434/v1", "api_key": "sk-local", "chat_model": "llama3",
        })
        print("[save preset]", r.status_code)

        presets = client.get("/api/settings/presets").json()
        print("[presets]", _escape(json.dumps({k: {**v, "has_key": v["has_key"]} for k, v in presets["presets"].items()})))

        r = client.post("/api/settings/provider/activate", json={"name": "测试预设"})
        print("[activate]", r.status_code, "| active_preset:", r.json()["active_preset"], "| base_url:", r.json()["provider"]["base_url"])

        # 3. 恢复 DeepSeek 默认并清理预设
        client.put("/api/settings", json={"provider": {"name": "deepseek", "base_url": "", "api_key": "", "chat_model": "", "reasoner_model": ""}})
        client.delete("/api/settings/presets/测试预设")
        s = client.get("/api/settings").json()
        print("[restored]", s["provider"]["name"], "| active_preset:", repr(s["active_preset"]), "| presets:", len(client.get('/api/settings/presets').json()['presets']))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
