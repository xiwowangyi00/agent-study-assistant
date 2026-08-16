# agent · 高校学生学习 Agent

面向高校学生的 AI 学习助手（**独立 Web 应用**）。四大能力模块 + 知识库检索 + 错题本 + 论文项目管理 + 可切换模型服务商，开箱即用。

> 深色/浅色 Morandi 莫兰迪配色 · 中文/English 双语 · 本地运行，数据不出本机。

---

## ✨ 功能一览

| 模块 | 能力 |
| --- | --- |
| 📚 **课程学习** | 上传课件/教材（PDF/Word/PPT/Markdown/文本）→ 知识库入库 → 总结重点 / 结构化笔记 / 思维导图 / 概念答疑 / 自测题（带来源引用） |
| ✏️ **作业与考试** | 思路引导（不代答）→ 详细解析 / 相似题 / 考点归纳；**错题本**（自动记录、考点聚合、错题重练） |
| 📄 **论文与科研** | 选题建议 / 开题大纲 / 写作润色 / **引用格式**（GB/T 7714 + APA 7 本地生成）/ 论文项目进度档案 |
| 🧮 **通用问答** | 计算（安全工具）、联网搜索（可选）、日常问答 |
| 🎨 **界面与设置** | 莫兰迪多主题、**跟随系统**深色模式、中英双语、**模型服务商预设一键切换**、权限开关、上下文用量显示、消息操作（复制/重新生成/继续） |

**技术底座**：FastAPI + DeepSeek（OpenAI 兼容，可换任意服务商）+ 自研 RAG（jieba 分词 + BM25 × TF-IDF 混合检索 + RRF 融合）+ SQLite 持久化 + 原生静态前端（无 Node 构建）。

---

## 🚀 快速开始

### 前置要求
- **Python 3.10+**（推荐 3.11+）
- 一个 **DeepSeek API Key**（https://platform.deepseek.com → API Keys，可改用任意 OpenAI 兼容服务商）

### 安装与启动（Windows）

```powershell
# 1. 下载本项目（GitHub 右上角 Download ZIP 解压，或 git clone）
cd agent

# 2. 创建虚拟环境并安装依赖
python -m venv .venv
.venv\Scripts\Activate.ps1        # 或双击 start.bat 一步到位
pip install -r requirements.txt

# 3. 配置密钥
copy .env.example .env            # 然后编辑 .env，填入 DEEPSEEK_API_KEY=sk-xxxx

# 4. 启动
python -m app.main                # 或双击 start.bat
```

浏览器打开 **http://127.0.0.1:8000** 即可使用。

### Linux / macOS

```bash
cd agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # 编辑填入 DEEPSEEK_API_KEY
bash start.sh                     # 或 python -m app.main
```

### 一键启动脚本
- `start.bat`（Windows）：自动建 venv → 装依赖 → 启动 → 打开浏览器
- `start.sh`（Linux/macOS）：同上

---

## ⚙️ 配置（`.env`）

复制 `.env.example` 为 `.env` 后按需修改：

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `DEEPSEEK_API_KEY` | 空 | **必填**。DeepSeek API Key（运行时也可在界面「设置 → 模型」里改） |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | OpenAI 兼容端点 |
| `CHAT_MODEL` / `REASONER_MODEL` | `deepseek-chat` / `deepseek-reasoner` | 对话 / 推理模型 |
| `TEMPERATURE` / `MAX_TOKENS` / `REQUEST_TIMEOUT` | 0.7 / 4096 / 120 | 生成参数 |
| `SEARCH_ENABLED` | `false` | 联网搜索（工具可用性，界面权限可覆盖） |
| `SESSION_MAX_MESSAGES` | 20 | 历史裁剪条数 |
| `CONTEXT_WINDOW` | 128000 | 输入栏上下文用量显示上限 |
| `MODULE_COURSE` / `MODULE_HOMEWORK` / `MODULE_THESIS` | true | 模块开关 |

> **运行时设置**（界面左下角 ⚙）：模型服务商（含**预设一键切换**）、语言、权限、主题——持久化在 `data/settings.json`，无需改 `.env`。

---

## 🎓 使用指南

1. **首屏能力卡片**：点卡片一键发起示例提问（课程 / 作业 / 论文 / 通用）。
2. **上传材料**：点输入框左侧 **＋** 或**拖拽文件**进聊天区 → 选择类型（课程材料 / 论文文献 / 其他）→ 自动解析入库。
3. **对话**：Enter 发送；消息悬停可 **复制 / 继续 / 重新生成**；回复期间可 **⏹ 停止**。
4. **模块自动路由**：说「帮我总结课件」「这道题怎么做」「论文开题怎么写」会自动进入对应模块并注入专用工作流。
5. **错题本**：做错的题让 Agent 记入（或侧边栏管理），按考点聚合、一键「错题重练」。
6. **论文项目**：记录题目/阶段/截止，对话中提进度即自动更新。
7. **会话管理**：侧边栏条目悬停可 **归档 / 删除**；顶栏 ⋯ 可重命名 / 置顶 / 清空上下文 / 删除；底部「🗄 已归档」可恢复。

---

## 📡 API 参考

基础地址 `http://127.0.0.1:8000`，聊天接口 SSE 流式。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| POST/GET/DELETE | `/api/sessions` | 创建 / 列表（`?archived=true` 看归档）/ 删除 |
| PUT | `/api/sessions/{id}` | 重命名 / 置顶 / 归档 |
| POST | `/api/sessions/{id}/messages` | 发送消息（SSE） |
| POST | `/api/sessions/{id}/regenerate` | 重新生成 |
| POST | `/api/sessions/{id}/clear` | 清空上下文 |
| GET | `/api/sessions/{id}/context` | 上下文 token 估算 |
| GET/POST | `/api/documents` | 材料列表 / 上传（`category`: course/thesis/other） |
| GET/PUT | `/api/profile` | 学生档案 |
| GET/POST/DELETE | `/api/courses` | 课程 |
| GET/POST | `/api/wrong-questions` | 错题（+`/stats` `/practice` `/review`） |
| GET/POST | `/api/thesis-projects` | 论文项目 |
| GET/PUT | `/api/settings` | 运行时设置（Key 打码） |
| GET/POST/DELETE | `/api/settings/presets` | 服务商预设 |
| POST | `/api/settings/provider/activate` | 一键切换服务商预设 |

**SSE 事件**：`module` / `tool_start` / `tool_result` / `delta` / `message` / `error`。

---

## 🧪 测试与开发

```powershell
pytest -q                                    # 86 个测试（单元 + 集成 + 端到端 + 护栏）
python scripts/bench_rag.py                  # RAG 性能基准（临时库，自动清理）
python scripts/eval_prompts.py [module]      # 提示词评测集（需服务运行 + Key）→ data/eval/
```

开发者文档见 **[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)**（架构、代码地图、如何扩展模块/工具、数据模型）。

---

## 📁 目录结构

```
agent/
├── app/                # FastAPI 应用
│   ├── main.py         # 入口（静态托管 web/）
│   ├── config.py       # .env 配置
│   ├── api/            # 路由（chat/documents/notebook/thesis/profile/settings）
│   ├── agent/          # 引擎 / 模块路由 / 工具注册 / 技能加载
│   ├── llm/            # DeepSeek 网关（对话/流式/工具调用）+ token 估算
│   ├── rag/            # 知识库：切分 / BM25×TF-IDF 混合检索 / RRF
│   ├── parsing/        # 文档解析（pdf/docx/pptx/txt/md）
│   ├── store/          # SQLite：画像/课程/错题/论文项目；内存会话
│   ├── skills/         # 三大模块工作流与输出模板（Markdown）
│   └── core/           # 运行时设置（服务商/语言/主题/权限）
├── web/                # 前端（原生 HTML/CSS/JS，无构建）
│   └── vendor/         # 本地化依赖：marked / KaTeX / Inter 字体（离线可用）
├── scripts/            # 冒烟 / 评测 / 基准脚本
├── tests/              # pytest 测试
├── docs/               # 开发者文档
├── data/               # 运行时数据（不入库）
├── requirements.txt
├── start.bat / start.sh
└── .env.example / .gitignore
```

---

## 🛠 常见问题

- **页面打不开 / 白屏**：先 `Ctrl+F5` 强刷（浏览器缓存）；确认服务启动成功（`GET /health` 返回 200）。
- **`/api/sessions` 405**：确认服务用的是最新代码（改动后需重启 `python -m app.main`）。
- **回答不检索知识库**：检查「设置 → 权限 → 知识库检索」是否开启；材料需先上传并解析成功（侧边栏显示块数）。
- **换模型服务商**：设置 → 模型 → 填 base_url/Key/模型 → 应用；或保存为预设一键切换。
- **数据备份**：备份 `data/` 目录（`app.db` + `settings.json`）即可迁移全部数据。
- **端口占用**：`python -m app.main` 默认 8000；改端口可 `uvicorn app.main:app --port 8080`。

---

## 📄 License

MIT —— 自由使用、修改、商用，保留版权声明即可（见 [LICENSE](LICENSE)）。
