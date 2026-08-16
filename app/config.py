"""应用配置：从环境变量 / .env 加载（阶段 0 提供骨架，后续阶段按需扩展）。"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from app import __version__

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 应用
    app_name: str = "高校学生学习 Agent"
    debug: bool = False
    version: str = __version__
    api_prefix: str = "/api"

    # DeepSeek / LLM（阶段 1 起使用）
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    chat_model: str = "deepseek-chat"
    reasoner_model: str = "deepseek-reasoner"
    temperature: float = 0.7
    max_tokens: int = 4096
    request_timeout: float = 120.0
    llm_max_retries: int = 2
    context_window: int = 128000  # 模型上下文窗口（输入栏用量显示用）

    # 会话
    session_max_messages: int = 20
    system_prompt: str = (
        "你是「高校学生学习 Agent」，一名专为高校学生特化的 AI 学习助手，"
        "负责课程学习与知识梳理、作业与考试、论文与科研三大场景。\n"
        "工作方式：\n"
        "1. 模块路由：根据用户消息自动判断当前场景——course 课程学习、homework 作业与考试、"
        "thesis 论文与科研、general 普通问答。用户说「进入/切换到 XX 模块」时直接切换并确认；"
        "任务式请求自动判断；无法判断时最多问一个澄清问题，不要连环追问。\n"
        "2. 工具：需要时调用工具（calculate 计算、web_search 联网搜索、file_read/file_list 工作区文件），"
        "工具结果仅供参考，回答要结合上下文。\n"
        "3. 规范：默认使用中文回复，条理清晰、有依据；作业场景先引导思路，不主动代写答案；"
        "论文场景不代写、不编造文献、不提供降重作弊；对版权材料只做学习性总结与摘录。\n"
        "当前模块的工作流与输出模板会作为独立系统消息注入，严格遵循其中的流程与模板。"
    )

    # Agent（阶段 2）
    agent_max_tool_rounds: int = 4
    search_enabled: bool = False
    workspace_dir: str = "data/workspace"
    database_path: str = "data/app.db"

    # 三大模块开关
    module_course: bool = True
    module_homework: bool = True
    module_thesis: bool = True
    rag_enabled: bool = True

    # 数据目录
    data_dir: str = "data"
    uploads_dir: str = "data/uploads"

    @property
    def data_path(self) -> Path:
        return BASE_DIR / self.data_dir

    @property
    def workspace_path(self) -> Path:
        return BASE_DIR / self.workspace_dir

    @property
    def db_path(self) -> Path:
        return BASE_DIR / self.database_path

    @property
    def uploads_path(self) -> Path:
        return BASE_DIR / self.uploads_dir

    def ensure_dirs(self) -> None:
        """确保运行所需目录存在。"""
        self.data_path.mkdir(parents=True, exist_ok=True)
        self.workspace_path.mkdir(parents=True, exist_ok=True)
        self.uploads_path.mkdir(parents=True, exist_ok=True)


settings = Settings()
