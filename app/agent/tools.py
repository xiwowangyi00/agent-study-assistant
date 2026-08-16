"""Agent 工具：注册机制与首批工具（安全计算 / 联网搜索 / 工作区文件）。

工具按 OpenAI function-calling 规范暴露给模型，handler 接收 dict 参数、返回字符串。
"""
import ast
import html
import json
import math
import operator
import re
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import httpx

from app.config import settings

MAX_FILE_READ = 200_000


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict
    handler: Callable[[dict], str]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def specs(self) -> list[dict]:
        """转成 OpenAI tools 参数格式。"""
        return [
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                },
            }
            for t in self._tools.values()
        ]

    def execute(self, name: str, arguments: str) -> str:
        """执行工具，参数为 JSON 字符串；任何异常都转为可读错误文本。"""
        tool = self._tools.get(name)
        if tool is None:
            return f"错误：未知工具 {name}"
        try:
            args = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError:
            return f"错误：工具参数不是合法 JSON：{arguments}"
        try:
            return tool.handler(args)
        except Exception as exc:  # noqa: BLE001 —— 工具错误以文本返回给模型
            return f"工具执行出错：{type(exc).__name__}: {exc}"


# ── 工具：安全计算 ────────────────────────────────────────────────────────────

_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.FloorDiv: operator.floordiv,
}

_MATH_NAMES = {
    name: getattr(math, name)
    for name in (
        "sqrt", "sin", "cos", "tan", "asin", "acos", "atan", "atan2",
        "log", "log10", "log2", "exp", "floor", "ceil", "fabs",
        "factorial", "degrees", "radians", "pi", "e", "tau",
    )
}


def _eval_expr(expr: str) -> float:
    """只允许算术表达式的安全求值（白名单 AST），杜绝任意代码执行。"""
    tree = ast.parse(expr, mode="eval")

    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
            return _BINOPS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = walk(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _MATH_NAMES:
            func = _MATH_NAMES[node.func.id]
            return func(*[walk(a) for a in node.args])
        if isinstance(node, ast.Name) and node.id in _MATH_NAMES and not callable(_MATH_NAMES[node.id]):
            return _MATH_NAMES[node.id]
        raise ValueError(f"不支持的表达式片段: {type(node).__name__}")

    result = walk(tree)
    if isinstance(result, float) and (math.isnan(result) or math.isinf(result)):
        raise ValueError("结果不是有限数值")
    return result


def _calculate_tool() -> Tool:
    def handler(args: dict) -> str:
        expr = str(args.get("expression", "")).strip()
        if not expr:
            return "错误：缺少 expression 参数"
        try:
            value = _eval_expr(expr)
        except Exception as exc:  # noqa: BLE001
            return f"错误：无法计算「{expr}」——{exc}"
        return f"计算「{expr}」的结果是 {value}"

    return Tool(
        name="calculate",
        description=(
            "安全地计算数学表达式。支持四则运算、**（幂）、%（取模）、//（整除）、一元正负，"
            "以及函数 sqrt/sin/cos/tan/log/log10/log2/exp/floor/ceil/factorial/degrees/radians，"
            "常量 pi/e/tau。示例：sqrt(2*8)+3**2、sin(pi/6)、factorial(5)、log(100, 10)。"
        ),
        parameters={
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "要计算的数学表达式"}
            },
            "required": ["expression"],
        },
        handler=handler,
    )


# ── 工具：联网搜索（可选） ────────────────────────────────────────────────────

def _clean_html(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def _duckduckgo_search(query: str, max_results: int = 5) -> str:
    resp = httpx.post(
        "https://html.duckduckgo.com/html/",
        data={"q": query},
        timeout=15,
        follow_redirects=True,
    )
    resp.raise_for_status()
    text = resp.text
    titles = re.findall(r'class="result__a"[^>]*>(.*?)</a>', text)
    links = re.findall(r'class="result__a"[^>]*href="([^"]+)"', text)
    snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', text)

    def real_url(link: str) -> str:
        if link.startswith("//duckduckgo.com/l/?uddg="):
            m = re.search(r"uddg=([^&]+)", link)
            return urllib.parse.unquote(m.group(1)) if m else link
        return html.unescape(link)

    lines = []
    for i in range(min(max_results, len(titles))):
        title = _clean_html(titles[i])
        url = real_url(links[i]) if i < len(links) else ""
        snippet = _clean_html(snippets[i]) if i < len(snippets) else ""
        lines.append(f"{i + 1}. {title}\n   {url}\n   {snippet}")
    return "\n".join(lines) if lines else "没有搜到相关结果"


def _web_search_tool() -> Tool:
    def handler(args: dict) -> str:
        from app.core.runtime import get_runtime

        if not get_runtime().permissions()["web_search"]:
            return "联网搜索已禁用：请在「设置 → 权限」中开启联网搜索"
        query = str(args.get("query", "")).strip()
        if not query:
            return "错误：缺少 query 参数"
        try:
            return _duckduckgo_search(query)
        except Exception as exc:  # noqa: BLE001
            return f"搜索失败：{type(exc).__name__}: {exc}"

    return Tool(
        name="web_search",
        description="联网搜索最新信息（仅在服务配置启用时可用）。适用于时效性内容、文献检索提示等。",
        parameters={
            "type": "object",
            "properties": {"query": {"type": "string", "description": "搜索关键词"}},
            "required": ["query"],
        },
        handler=handler,
    )


# ── 工具：工作区文件 ──────────────────────────────────────────────────────────

def _safe_resolve(rel: str) -> Path | None:
    """把相对路径解析到工作区根内，越界返回 None。"""
    base = settings.workspace_path.resolve()
    target = (base / rel).resolve()
    return target if target.is_relative_to(base) else None


def _file_read_tool() -> Tool:
    def handler(args: dict) -> str:
        from app.core.runtime import get_runtime

        if not get_runtime().permissions()["file_access"]:
            return "文件工具已禁用：请在「设置 → 权限」中开启工作区文件读写"
        rel = str(args.get("path", "")).strip()
        if not rel:
            return "错误：缺少 path 参数"
        target = _safe_resolve(rel)
        if target is None:
            return "错误：不允许访问工作区之外的文件"
        if not target.is_file():
            return f"文件不存在：{rel}"
        data = target.read_text(encoding="utf-8", errors="replace")
        if len(data) > MAX_FILE_READ:
            data = data[:MAX_FILE_READ] + "\n…（内容过长已截断）"
        return data

    return Tool(
        name="file_read",
        description="读取工作区 data/workspace 内的文本文件（UTF-8）。用于读取用户已放入工作区的材料。",
        parameters={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "相对工作区的文件路径，如 notes/重点总结.md"}},
            "required": ["path"],
        },
        handler=handler,
    )


def _file_list_tool() -> Tool:
    def handler(args: dict) -> str:
        from app.core.runtime import get_runtime

        if not get_runtime().permissions()["file_access"]:
            return "文件工具已禁用：请在「设置 → 权限」中开启工作区文件读写"
        root = settings.workspace_path
        files = sorted(
            p.relative_to(root).as_posix()
            for p in root.rglob("*")
            if p.is_file()
        )
        return "\n".join(files) if files else "工作区为空（data/workspace）"

    return Tool(
        name="file_list",
        description="列出工作区 data/workspace 内的所有文件（相对路径）。",
        parameters={"type": "object", "properties": {}},
        handler=handler,
    )


# ── 工具：知识库检索 ──────────────────────────────────────────────────────────

def _knowledge_search_tool() -> Tool:
    def handler(args: dict) -> str:
        from app.core.runtime import get_runtime

        if not get_runtime().permissions()["knowledge_search"]:
            return "知识库检索已禁用：请在「设置 → 权限」中开启知识库检索"
        query = str(args.get("query", "")).strip()
        if not query:
            return "错误：缺少 query 参数"
        category = str(args.get("category", "")).strip() or None
        from app.rag.kb import get_kb

        results = get_kb().search(query, top_k=5, category=category)
        if not results:
            return "知识库为空：还没有上传任何学习材料。请先上传课程课件/教材等文档。"
        lines = []
        for i, r in enumerate(results, 1):
            source = r["doc_name"]
            if r.get("section"):
                source += f" · {r['section']}"
            lines.append(
                f"{i}. [来源] {source}\n"
                f"   片段：{r['chunk_text']}\n"
                f"   （相关度 {r['score']:.4f}）"
            )
        return "\n\n".join(lines)

    return Tool(
        name="knowledge_search",
        description=(
            "检索用户已上传的学习材料知识库（BM25 关键词 + TF-IDF 向量混合检索），"
            "返回相关片段及来源（文档名 · 章节）。可用 category 限定检索范围（course 课程材料 / thesis 论文文献）。"
            "适合回答「材料里怎么说的」「复习某知识点」「这篇文献讲了什么」这类问题；"
            "引用检索内容时用 [来源：文档名 · 章节] 标注。"
        ),
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "检索关键词/问题"},
                "category": {
                    "type": "string",
                    "enum": ["course", "thesis", "other"],
                    "description": "限定文献分类（可空）",
                },
            },
            "required": ["query"],
        },
        handler=handler,
    )


# ── 工具：错题本（阶段 4：作业与考试） ──────────────────────────────────────

def _wrong_question_add_tool() -> Tool:
    def handler(args: dict) -> str:
        question = str(args.get("question", "")).strip()
        if not question:
            return "错误：缺少 question 参数"
        from app.store.notebook import get_notebook

        record = get_notebook().add(
            question=question,
            subject=str(args.get("subject", "")).strip(),
            answer=str(args.get("answer", "")).strip(),
            analysis=str(args.get("analysis", "")).strip(),
            knowledge_points=args.get("knowledge_points"),
            source="agent",
        )
        points = "、".join(record["knowledge_points"]) or "未标注"
        return f"已记录错题 #{record['id']}（学科：{record['subject'] or '未知'}，考点：{points}）。"

    return Tool(
        name="wrong_question_add",
        description=(
            "把一道做错的题目存入错题本。用户确认做错、答案不对、或要求记入错题本时调用；"
            "尽量填全题目原文、正确答案、简要解析与考点（知识点）。"
        ),
        parameters={
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "题目原文"},
                "subject": {"type": "string", "description": "学科，如：高等数学"},
                "answer": {"type": "string", "description": "正确答案"},
                "analysis": {"type": "string", "description": "简要解析/错因"},
                "knowledge_points": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "考点/知识点列表，如 [\"极限\", \"洛必达法则\"]",
                },
            },
            "required": ["question"],
        },
        handler=handler,
    )


def _wrong_question_search_tool() -> Tool:
    def handler(args: dict) -> str:
        from app.store.notebook import get_notebook

        keyword = str(args.get("keyword", "")).strip()
        knowledge_point = str(args.get("knowledge_point", "")).strip()
        records = get_notebook().list(knowledge_point=knowledge_point or None)
        if keyword:
            records = [
                r
                for r in records
                if keyword in r["question"]
                or keyword in r["subject"]
                or keyword in r["answer"]
            ]
        if not records:
            return "错题本为空或没有匹配的错题。"
        lines = []
        for r in records[:5]:
            status = "已掌握" if r["reviewed"] else "未掌握"
            points = "、".join(r["knowledge_points"]) or "未标注"
            lines.append(
                f"#{r['id']} [{r['subject'] or '未知'}|{status}] 考点：{points}\n"
                f"   题目：{r['question'][:100]}\n"
                f"   答案：{r['answer'][:60]}"
            )
        more = f"\n…共 {len(records)} 条，仅显示前 5 条" if len(records) > 5 else ""
        return "\n\n".join(lines) + more

    return Tool(
        name="wrong_question_search",
        description=(
            "检索错题本：按关键词或考点查找已记录的错题，返回题目、答案与考点。"
            "适合「错题复习」「同类题推送」「查我哪些题做错了」等场景。"
        ),
        parameters={
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "题目/学科关键词（可空）"},
                "knowledge_point": {"type": "string", "description": "考点/知识点（可空）"},
            },
        },
        handler=handler,
    )


# ── 工具：引用格式（GB/T 7714 / APA 7，阶段 5） ─────────────────────────────

def _gb_authors(authors: str) -> str:
    """GB/T 7714：作者之间用中文顿号，末尾加点。"""
    parts = [a.strip() for a in re.split(r"[,，;；]+", authors) if a.strip()]
    return "、".join(parts) + "." if parts else ""


def _apa_authors(authors: str) -> str:
    """APA 7：英文姓名转『姓, 名首字母.』；多人逗号分隔，最后一人前加 &。"""
    parts = [a.strip() for a in re.split(r"[,，;；]+", authors) if a.strip()]
    if not parts:
        return ""
    converted = []
    for p in parts:
        if re.search(r"[\u4e00-\u9fff]", p):
            converted.append(p)
        else:
            words = p.split()
            if len(words) >= 2:
                surname = words[-1]
                initials = " ".join(w[0] + "." for w in words[:-1])
                converted.append(f"{surname}, {initials}")
            else:
                converted.append(p)
    if len(converted) == 1:
        return converted[0]
    return ", ".join(converted[:-1]) + " & " + converted[-1]


def _citation_text(args: dict) -> str:
    """按字段生成 GB/T 7714-2015 与 APA 7 两种引用（本地规则，不产生幻觉）。"""
    type_ = str(args.get("type", ""))
    year = str(args.get("year", "")).strip()
    title = str(args.get("title", "")).strip()
    authors = str(args.get("authors", "")).strip()
    gb_a = _gb_authors(authors)
    apa_a = _apa_authors(authors)
    gb = apa = ""

    if type_ == "journal":
        journal = str(args.get("journal", "")).strip()
        vol = str(args.get("volume", "")).strip()
        issue = str(args.get("issue", "")).strip()
        pages = str(args.get("pages", "")).strip()
        gb = f"{gb_a} {title}[J]. {journal}, {year}, {vol}({issue}): {pages}."
        apa = f"{apa_a} ({year}). {title}. *{journal}*, *{vol}*({issue}), {pages}."
    elif type_ == "book":
        edition = str(args.get("edition", "")).strip()
        place = str(args.get("place", "")).strip()
        publisher = str(args.get("publisher", "")).strip()
        pages = str(args.get("pages", "")).strip()
        gb = f"{gb_a} {title}[M]."
        if edition:
            gb += f" {edition}."
        gb += f" {place}: {publisher}, {year}."
        if pages:
            gb += f" {pages}."
        apa = f"{apa_a} ({year}). *{title}*"
        if edition:
            apa += f" ({edition})"
        apa += f". {publisher}."
    elif type_ == "conference":
        conf = str(args.get("conference", "")).strip()
        place = str(args.get("place", "")).strip()
        publisher = str(args.get("publisher", "")).strip()
        pages = str(args.get("pages", "")).strip()
        gb = f"{gb_a} {title}[C]//{conf}. {place}: {publisher}, {year}: {pages}."
        apa = f"{apa_a} ({year}). {title} [Conference paper]. {conf}, {place}."
    elif type_ == "thesis":
        city = str(args.get("city", "")).strip()
        school = str(args.get("school", "")).strip()
        gb = f"{gb_a} {title}[D]. {city}: {school}, {year}."
        apa = f"{apa_a} ({year}). *{title}* [Doctoral dissertation, {school}]."
    elif type_ == "web":
        site = str(args.get("site", "")).strip()
        url = str(args.get("url", "")).strip()
        access = str(args.get("access_date", "")).strip()
        pub_date = str(args.get("pub_date", "")).strip()
        gb = f"{gb_a} {title}[EB/OL]. ({pub_date})[{access}]. {url}."
        apa = f"{apa_a} ({pub_date or 'n.d.'}). *{title}*. {site}. {url}"

    if not gb:
        return "错误：不支持的文献类型（可选 journal / book / conference / thesis / web）"
    return (
        f"GB/T 7714-2015：\n{gb}\n\nAPA 7：\n{apa}\n\n"
        "（请对照原文核对页码/DOI/发布信息）"
    )


def _citation_format_tool() -> Tool:
    def handler(args: dict) -> str:
        return _citation_text(args)

    return Tool(
        name="citation_format",
        description=(
            "把文献信息格式化为标准引用（GB/T 7714-2015 与 APA 7 两种）。"
            "输入文献类型与字段（作者/题目/年份/期刊/卷期/页码/出版社/网址等），"
            "输出两种规范的引用条目。用于论文参考文献排版。"
        ),
        parameters={
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["journal", "book", "conference", "thesis", "web"],
                    "description": "文献类型",
                },
                "authors": {"type": "string", "description": "作者，多人用逗号分隔，如：张三, 李四 或 San Zhang"},
                "title": {"type": "string", "description": "题名/书名"},
                "year": {"type": "string", "description": "年份"},
                "journal": {"type": "string", "description": "期刊名（journal 必填）"},
                "volume": {"type": "string", "description": "卷"},
                "issue": {"type": "string", "description": "期"},
                "pages": {"type": "string", "description": "页码，如 45-60"},
                "publisher": {"type": "string", "description": "出版社（book/conference 用）"},
                "place": {"type": "string", "description": "出版地"},
                "edition": {"type": "string", "description": "版次（book 用）"},
                "city": {"type": "string", "description": "城市（thesis 用）"},
                "school": {"type": "string", "description": "学校（thesis 用）"},
                "conference": {"type": "string", "description": "会议/论文集名（conference 用）"},
                "site": {"type": "string", "description": "网站名（web 用）"},
                "url": {"type": "string", "description": "网址（web 用）"},
                "pub_date": {"type": "string", "description": "发布日期（web 用）"},
                "access_date": {"type": "string", "description": "引用日期（web 用）"},
            },
            "required": ["type", "authors", "title", "year"],
        },
        handler=handler,
    )


# ── 工具：论文项目进度（阶段 5） ─────────────────────────────────────────────

def _thesis_project_save_tool() -> Tool:
    def handler(args: dict) -> str:
        title = str(args.get("title", "")).strip()
        if not title:
            return "错误：缺少 title 参数"
        from app.store.thesis import get_thesis_projects

        record = get_thesis_projects().save(
            title=title,
            direction=str(args.get("direction", "")).strip(),
            stage=str(args.get("stage", "选题")).strip() or "选题",
            deadline=str(args.get("deadline", "")).strip(),
            outline=str(args.get("outline", "")).strip(),
        )
        return (
            f"已保存论文项目「{record['title']}」"
            f"（阶段：{record['stage']}，截止：{record['deadline'] or '未设置'}）。"
        )

    return Tool(
        name="thesis_project_save",
        description=(
            "记录或更新用户的论文项目进度（题目、方向、阶段、截止时间、大纲）。"
            "用户提到论文题目/开题/进度/截止日期时调用；同题目视为更新已有项目。"
        ),
        parameters={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "论文题目"},
                "direction": {"type": "string", "description": "研究方向"},
                "stage": {"type": "string", "description": "阶段：选题/文献综述/开题/写作/修改定稿/答辩"},
                "deadline": {"type": "string", "description": "截止时间，如 2026-12-01"},
                "outline": {"type": "string", "description": "大纲或备注"},
            },
            "required": ["title"],
        },
        handler=handler,
    )


def build_default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(_calculate_tool())
    registry.register(_web_search_tool())
    registry.register(_file_read_tool())
    registry.register(_file_list_tool())
    registry.register(_knowledge_search_tool())
    registry.register(_wrong_question_add_tool())
    registry.register(_wrong_question_search_tool())
    registry.register(_citation_format_tool())
    registry.register(_thesis_project_save_tool())
    return registry
