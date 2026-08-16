# 开发者文档（agent）

面向想要扩展、修改或部署本项目的开发者。项目为纯 Python 3.10+ / FastAPI 后端 + 原生静态前端，**无 Node 构建步骤**。

---

## 1. 架构总览

```
浏览器（web/ 原生 JS）
   │  HTTP + SSE 流式
   ▼
FastAPI（app/main.py）
   ├── /api/sessions/*     会话与对话（SSE）
   ├── /api/documents/*    上传 → 解析 → 知识库
   ├── /api/settings/*     运行时设置 / 服务商预设
   ├── /api/* (profile/courses/wrong-questions/thesis-projects)
   │
   ▼
AgentEngine（app/agent/engine.py）
   ├── ModuleRouter         模块路由（课程/作业/论文/通用）
   ├── ToolRegistry         工具注册与执行（函数调用循环）
   ├── skills/*.md          模块工作流与输出模板（注入 system）
   ├── LLMClient            DeepSeek / OpenAI 兼容网关
   ├── KnowledgeBase        知识库（BM25 × TF-IDF + RRF）
   └── SQLite / 内存存储     画像、课程、错题、论文项目、会话
```

### 关键设计
- **无框架前端**：`web/` 为原生 HTML/CSS/JS，由 FastAPI `StaticFiles` 托管；`vendor/` 已本地化（marked / KaTeX / 字体），**离线可用**。
- **注入式依赖**：`app/api/deps.py` 用 `Depends` 组装 LLM / 会话 / 引擎，测试用 `dependency_overrides` 替换（见下）。
- **双路检索**：BM25（关键词）+ TF-IDF 稀疏向量（余弦），RRF 融合 + 精确短语加权；检索单元是「chunk」（带文档名与章节）。
- **提示词即技能**：三大模块的行为与输出模板全部写在 `app/skills/*.md`，改文档即可调行为，无需动代码。

---

## 2. 代码地图

| 路径 | 职责 |
| --- | --- |
| `app/main.py` | 应用工厂：路由挂载 + 静态托管 + 建库 |
| `app/config.py` | pydantic-settings 读取 `.env`（含默认值） |
| `app/api/chat.py` | 会话 CRUD、消息流式、重新生成、清空、上下文计量 |
| `app/api/documents.py` | 上传（安全文件名、类型白名单、分类） |
| `app/api/notebook.py` | 错题本 CRUD / 考点统计 / 重练组卷 |
| `app/api/thesis.py` | 论文项目档案 |
| `app/api/profile.py` | 学生画像 / 课程 / 模块列表 |
| `app/api/settings.py` | 运行时设置 + 服务商预设 + 一键激活 |
| `app/agent/engine.py` | 路由 → 工具循环 → 落库 → SSE 事件流 |
| `app/agent/router.py` | 规则式模块路由（关键词 + 切换指令） |
| `app/agent/tools.py` | Tool 注册；calculate / web_search / file_* / knowledge_search / wrong_question_* / citation_format / thesis_project_save |
| `app/agent/skills.py` | 技能 Markdown 加载（带缓存） |
| `app/llm/client.py` | 异步 OpenAI 兼容客户端（工具调用 / JSON 模式 / 重试） |
| `app/llm/tokens.py` | CJK 启发式 token 估算 |
| `app/rag/kb.py` | KnowledgeBase：入库 / 去重 / 双路检索 / RRF |
| `app/rag/chunker.py` | 章节感知切分（标题/段落边界） |
| `app/parsing/parser.py` | pdf/docx/pptx/txt/md 文本提取 |
| `app/store/` | SQLite 持久化（db / memory / notebook / thesis）+ 内存会话 |
| `app/core/runtime.py` | 运行时设置（JSON 持久化，与 .env 合并） |

---

## 3. 如何扩展

### 3.1 新增一个工具
1. 在 `app/agent/tools.py` 写 `def _my_tool() -> Tool`（name/description/parameters/handler）。
2. 在 `build_default_registry()` 注册。
3. 引擎自动把工具暴露给模型（function calling），无需改 engine。

```python
def _echo_tool() -> Tool:
    def handler(args: dict) -> str:
        return "echo: " + str(args.get("text", ""))
    return Tool(
        name="echo",
        description="把输入原样返回（示例工具）",
        parameters={"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
        handler=handler,
    )
```

### 3.2 新增 / 调整模块行为
- 改 `app/skills/<module>.md`：工作流、输出模板、红线（不代写 / 不编造文献等）。
- 改 `app/agent/router.py`：`_KEYWORDS` 增删关键词。
- 路由逻辑在 `app/agent/engine.py` 的 `run()`。

### 3.3 新增数据表
1. `app/store/db.py` 的 `_SCHEMA` 加 `CREATE TABLE ...`（旧库迁移在 `init_db` 里加 `ALTER` 判断）。
2. 新建或扩展 `app/store/*.py` 的 Store 类（参照 `memory.py` / `notebook.py`）。
3. 需要暴露 API 则在 `app/api/` 加 router，`main.py` 挂载。

### 3.4 新增 API 路由
参照 `app/api/chat.py`：`APIRouter` + 依赖注入（`Depends(get_xxx)`）+ SSE（如需流式）。

---

## 4. 数据模型

SQLite 库 `data/app.db`：

- `student_profile`：学校 / 专业 / 年级（单行 id=1）
- `courses`：课程名 / 学期 / 状态
- `documents`：材料（名称 / 状态 / 分类 course|thesis|other / 内容哈希去重）
- `chunks`：知识库切片（doc_id / 章节 section / 文本）
- `wrong_questions`：错题（题目 / 答案 / 解析 / 考点 JSON / 是否已掌握）
- `thesis_projects`：论文项目（题目 / 方向 / 阶段 / 截止 / 大纲）

运行时设置 `data/settings.json`：provider（name/base_url/api_key/chat_model/reasoner_model）、provider_presets、language、theme、permissions。

会话存内存（重启即清空）；如需持久化会话，可把 `SessionStore` 换成 SQLite 实现（接口已预留）。

---

## 5. 测试

```powershell
pytest -q          # 全部测试
```

测试策略：
- **LLM 不联网**：`httpx.MockTransport` 模拟 DeepSeek 响应（`tests/test_llm_client.py`）。
- **引擎端到端**：`ScriptedLLM` 脚本化工具调用 + 临时知识库/错题本（`tests/test_e2e.py`）。
- **依赖替换**：`app.dependency_overrides[get_llm]` / `get_engine` / `get_notebook` 注入替身。
- **隔离**：临时 `tmp_path` 数据库，monkeypatch 单例（`app.rag.kb._kb` 等）。

> 注意：`get_engine` 通过 `Depends(get_llm)` 注入 LLM，覆盖 `get_llm` 即可替换引擎底层模型；若引擎被缓存（`app.state.engine`），先置 `app.state.engine = None`。

---

## 6. 性能基准

```powershell
python scripts/bench_rag.py
```

参考值（本项目实测，≈13 万字符中文文档）：
- 切分：~0.001s / 2000 块
- 入库 + BM25/TF-IDF 索引：~0.46s
- 检索（top-5）：平均 ~6ms，最大 ~23ms

---

## 7. 部署提示

- **生产**：`uvicorn app.main:app --host 0.0.0.0 --port 8000`（建议反代 + HTTPS）。
- **Docker**（可选，自行构建）：基于 `python:3.11-slim`，安装 `requirements.txt`，复制 `app/ web/ scripts/`，CMD 启动 uvicorn。
- **数据备份**：`data/` 整个目录（`app.db` + `settings.json` + `uploads/`）。
- **密钥安全**：`DEEPSEEK_API_KEY` 只存 `.env`（已被 `.gitignore` 排除），运行时 Key 写入 `data/settings.json`（亦不入库）。
