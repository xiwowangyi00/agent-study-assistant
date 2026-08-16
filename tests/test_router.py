"""模块路由单元测试。"""
from app.agent.router import ModuleRouter


def test_switch_detection():
    router = ModuleRouter()
    assert router.detect_switch("进入作业模式") == "homework"
    assert router.detect_switch("切换到论文模块") == "thesis"
    assert router.detect_switch("换到课程学习") == "course"
    assert router.detect_switch("打开普通问答") == "general"
    assert router.detect_switch("帮我总结课件") is None


def test_classify_keywords():
    router = ModuleRouter()
    assert router.classify("帮我总结这份课件") == "course"
    assert router.classify("这道题怎么做") == "homework"
    assert router.classify("论文开题怎么写") == "thesis"
    assert router.classify("你好") == "general"
    assert router.classify("第二题呢") == "homework"
    assert router.classify("帮我看看这篇文献的综述结构") == "thesis"


def test_classify_ambiguous_falls_back_to_general():
    router = ModuleRouter()
    # "解析" 在 homework 出现 1 次，无竞争 → homework
    assert router.classify("解析一下") == "homework"
    # 无任何关键词 → general
    assert router.classify("今天天气怎么样") == "general"
