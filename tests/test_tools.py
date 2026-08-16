"""工具注册与执行测试。"""
from app.agent.tools import ToolRegistry, build_default_registry


def test_registry_execute_calculate():
    registry = build_default_registry()
    assert "42" in registry.execute("calculate", '{"expression": "6*7"}')
    assert "3" in registry.execute("calculate", '{"expression": "sqrt(9)"}')
    assert "120" in registry.execute("calculate", '{"expression": "factorial(5)"}')


def test_calculate_rejects_arbitrary_code():
    registry = build_default_registry()
    result = registry.execute(
        "calculate", '{"expression": "__import__(\'os\').system(\'echo hi\')"}'
    )
    assert "错误" in result


def test_calculate_rejects_invalid():
    registry = build_default_registry()
    assert "错误" in registry.execute("calculate", '{"expression": "1/0"}')
    assert "错误" in registry.execute("calculate", "not-json")


def test_unknown_tool():
    registry = build_default_registry()
    assert "未知工具" in registry.execute("nope", "{}")


def test_specs_shape():
    registry = build_default_registry()
    specs = registry.specs()
    names = {s["function"]["name"] for s in specs}
    assert {"calculate", "web_search", "file_read", "file_list"} <= names
    calc = next(s for s in specs if s["function"]["name"] == "calculate")
    assert "expression" in calc["function"]["parameters"]["properties"]
