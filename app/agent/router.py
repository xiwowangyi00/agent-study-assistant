"""模块路由：规则式意图识别。

阶段 2 先用关键词 + 显式切换指令；后续可升级为 LLM 分类（课程/作业/论文/普通）。
"""
import re

MODULES: dict[str, str] = {
    "course": "课程学习与知识梳理",
    "homework": "作业与考试",
    "thesis": "论文与科研",
    "general": "普通问答",
}

_KEYWORDS: dict[str, tuple[str, ...]] = {
    "course": (
        "课件", "教材", "讲义", "课本", "笔记", "总结", "思维导图", "复习", "预习",
        "章节", "知识点", "概念", "课程", "听讲", "上课", "自测",
    ),
    "homework": (
        "作业", "题目", "题", "考试", "试卷", "考点", "解析", "解题", "错题",
        "真题", "习题", "答题", "选择题", "填空题", "计算题",
    ),
    "thesis": (
        "论文", "开题", "文献", "综述", "引用", "润色", "查重", "选题", "科研",
        "课题", "答辩", "提纲", "大纲", "写作", "摘要", "参考文献",
    ),
}

_SWITCH_RE = re.compile(
    r"(进入|切到|切换到|换到|打开|改为|设为)\s*(课程学习|笔记|作业|考试|论文|科研|普通问答|课程|学习)"
)

_SWITCH_MAP = {
    "课程学习": "course", "笔记": "course", "课程": "course", "学习": "course",
    "作业": "homework", "考试": "homework",
    "论文": "thesis", "科研": "thesis",
    "普通问答": "general",
}


class ModuleRouter:
    """模块路由：返回 course / homework / thesis / general。"""

    def detect_switch(self, text: str) -> str | None:
        """识别显式切换指令，命中返回目标模块，否则 None。"""
        m = _SWITCH_RE.search(text)
        return _SWITCH_MAP.get(m.group(2)) if m else None

    def classify(self, text: str) -> str:
        """关键词打分路由：2 个及以上且远超其他模块 → 确定；单命中且无竞争 → 确定；否则 general。"""
        scores = {
            mod: sum(1 for w in words if w in text)
            for mod, words in _KEYWORDS.items()
        }
        best, best_score = max(scores.items(), key=lambda kv: kv[1])
        if best_score == 0:
            return "general"
        others = [v for k, v in scores.items() if k != best]
        if best_score >= 2 and best_score > max(others):
            return best
        if best_score == 1 and max(others) == 0:
            return best
        return "general"
