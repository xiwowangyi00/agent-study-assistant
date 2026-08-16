"""提示词评测集（阶段 8）：固定用例跑真实 Agent，输出到 data/eval/<id>.md 供质量对照。

前置条件：服务已启动（python -m app.main）+ .env 已配 Key。

用法：
  python scripts/eval_prompts.py          # 跑全部用例
  python scripts/eval_prompts.py course   # 只跑某个模块（course/homework/thesis/general）
"""
import json
import sys
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
CASES_PATH = Path(__file__).parent / "eval_cases.json"
OUT_DIR = Path("data/eval")


def run_case(client: httpx.Client, case: dict) -> tuple[list[dict], str]:
    sid = client.post("/api/sessions").json()["id"]
    events: list[dict] = []
    with client.stream(
        "POST", f"/api/sessions/{sid}/messages", json={"content": case["prompt"]}
    ) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))
    final = "".join(e["content"] for e in events if e["type"] == "delta")
    return events, final


def main() -> int:
    only = sys.argv[1] if len(sys.argv) > 1 else None
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))["cases"]
    if only:
        cases = [c for c in cases if c["module"] == only]
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    with httpx.Client(base_url=BASE, timeout=300, trust_env=False) as client:
        for case in cases:
            print(f"[{case['id']}] {case['prompt'][:36]}…")
            try:
                events, final = run_case(client, case)
            except Exception as exc:  # noqa: BLE001
                print(f"  FAIL: {type(exc).__name__}: {exc}")
                continue
            md = OUT_DIR / f"{case['id']}.md"
            lines = [f"# {case['id']}", "", f"> 模块：{case['module']} ｜ 提示词：{case['prompt']}", ""]
            for ev in events:
                if ev["type"] in ("module", "tool_start", "tool_result", "error"):
                    lines.append(f"- **{ev['type']}**: {json.dumps(ev, ensure_ascii=False)[:220]}")
            lines += ["", "## 输出", "", final or "（无输出）", ""]
            md.write_text("\n".join(lines), encoding="utf-8")
            print(f"  -> {md}（{len(final)} 字）")
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
